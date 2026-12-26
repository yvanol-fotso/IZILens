"""Extraction générique pour tous les pays et tous les documents d'identité.

Trois sources, dans l'ordre : la zone MRZ (norme OACI 9303 : passeports, cartes d'identité, titres de séjour),
les étiquettes multilingues (français, anglais, espagnol, portugais) puis, pour tout le reste, les lignes lues
telles quelles. Rien de ce qui est lu n'est jeté : ce qui n'entre pas dans un champ connu est renvoyé dans « other_data ».
"""

import re
from dataclasses import dataclass, field
from datetime import date

from app.shared.ocr.cni_cameroun import RawField, _norm, _value_below
from app.shared.ocr.types import OcrLine

CORE_FIELDS = ("surname", "given_names", "date_of_birth", "place_of_birth", "sex", "height", "profession", "date_of_expiry")

# alias normalisés (A-Z0-9 sans accents) ; les étiquettes bilingues « NOM/SURNAME » sont reconnues par inclusion
_LABELS: dict[str, tuple[str, ...]] = {
    "surname": ("SURNAME", "LASTNAME", "FAMILYNAME", "NOMDEFAMILLE", "NOM", "APELLIDOS", "APELIDOS", "NOMEDEFAMILIA", "SURNAMENOM"),
    "given_names": ("GIVENNAMES", "GIVENNAME", "FIRSTNAME", "FIRSTNAMES", "FORENAMES", "PRENOMS", "PRENOM", "NOMBRES", "NOMBRE", "NOMES", "PRENOMSGIVENNAMES"),
    "date_of_birth": ("DATEOFBIRTH", "BIRTHDATE", "DOB", "DATEDENAISSANCE", "NEELE", "FECHADENACIMIENTO", "DATADENASCIMENTO"),
    "place_of_birth": ("PLACEOFBIRTH", "BIRTHPLACE", "LIEUDENAISSANCE", "LUGARDENACIMIENTO", "LOCALDENASCIMENTO"),
    "sex": ("SEX", "SEXE", "SEXO", "GENDER"),
    "height": ("HEIGHT", "TAILLE", "ESTATURA", "ALTURA"),
    "profession": ("OCCUPATION", "PROFESSION", "PROFESION", "PROFISSAO"),
    "date_of_expiry": (
        "DATEOFEXPIRY", "EXPIRYDATE", "DATEOFEXPIRATION", "EXPIRESON", "VALIDUNTIL", "DATEDEXPIRATION",
        "VALABLEJUSQUAU", "FECHADEEXPIRACION", "DATADEVALIDADE", "EXPIRES",
    ),
    "nationality": ("NATIONALITY", "NATIONALITE", "NACIONALIDAD", "NACIONALIDADE"),
    "document_number": (
        "DOCUMENTNO", "DOCUMENTNUMBER", "PASSPORTNO", "PASSPORTNUMBER", "CARDNO", "CARDNUMBER", "IDNO", "IDNUMBER",
        "NATIONALIDNUMBER", "NUMERODUDOCUMENT", "NUMERODEDOCUMENT", "NUMERODEPASSEPORT", "NUMERODELACARTE",
        "NUMERODOCUMENTO", "NUMERODEIDENTIFICATION", "NUMEROIDENTIFIANT",
    ),
    "personal_number": ("PERSONALNO", "PERSONALNUMBER", "NUMEROPERSONNEL", "NIU", "NIF", "TAXID"),
    "issue_date": ("DATEOFISSUE", "ISSUEDATE", "DATEDELIVRANCE", "DATEDEDELIVRANCE", "DELIVREELE", "DELIVRELE", "FECHADEEMISION"),
    "issuing_authority": ("AUTHORITY", "ISSUINGAUTHORITY", "AUTORITE", "AUTORIDAD", "DELIVREPAR", "ISSUEDBY"),
    "issuing_country": ("ISSUINGSTATE", "COUNTRYOFISSUE", "ISSUINGCOUNTRY", "PAYSDEMISSION", "CODEOFISSUINGSTATE"),
    "address": ("ADDRESS", "ADRESSE", "DOMICILE", "RESIDENCE", "DIRECCION", "ENDERECO"),
    "father_name": ("FATHER", "FATHERSNAME", "PERE", "NOMDUPERE", "PADRE"),
    "mother_name": ("MOTHER", "MOTHERSNAME", "MERE", "NOMDELAMERE", "MADRE"),
    "marital_status": ("MARITALSTATUS", "SITUATIONFAMILIALE", "ETATCIVIL", "ESTADOCIVIL"),
    "blood_group": ("BLOODGROUP", "GROUPESANGUIN", "GRUPOSANGUINEO"),
    "signature": ("SIGNATURE", "SIGNATUREDUTITULAIRE", "FIRMA", "ASSINATURA"),
}
_SHORT = {alias for aliases in _LABELS.values() for alias in aliases if len(alias) <= 4}
_MRZ_CHARS = re.compile(r"^[A-Z0-9<]{20,}$")
_DATE_IN_TEXT = re.compile(r"\b\d{1,2}\s*[./-]\s*\d{1,2}\s*[./-]\s*\d{4}\b")
_NUM_FIX = str.maketrans({"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8", "G": "6"})
_ALPHA_FIX = str.maketrans({"0": "O", "1": "I", "5": "S", "8": "B", "2": "Z"})


@dataclass
class GenericExtraction:
    fields: dict[str, RawField] = field(default_factory=dict)
    extras: dict[str, RawField] = field(default_factory=dict)
    unlabeled: list[OcrLine] = field(default_factory=list)
    mrz: dict | None = None
    recognized: bool = False
    line_count: int = 0


def _label_score(text: str, alias: str) -> float:
    n = _norm(text)
    if not n:
        return 0.0
    if n == alias:
        return 1.0
    if len(alias) >= 5 and alias in n and len(n) <= len(alias) + 22:
        return 0.95
    if alias in _SHORT:
        return 0.0
    from difflib import SequenceMatcher

    return SequenceMatcher(None, n, alias).ratio()


def label_of(text: str) -> str | None:
    """Nom du champ si la ligne est une étiquette (« NOM / SURNAME », « Date of birth »…), sinon None."""
    clean = text.split(":")[0] if ":" in text else text
    best, best_score = None, 0.0
    for name, aliases in _LABELS.items():
        for alias in aliases:
            score = _label_score(clean, alias)
            if score > best_score:
                best, best_score = name, score
    return best if best_score >= 0.8 else None


def _yymmdd(value: str, *, expiry: bool, today: date) -> str | None:
    v = value.translate(_NUM_FIX)
    if not re.fullmatch(r"\d{6}", v):
        return None
    yy, mm, dd = int(v[:2]), int(v[2:4]), int(v[4:6])
    year = 2000 + yy if expiry or yy <= today.year % 100 else 1900 + yy
    try:
        date(year, mm, dd)
    except ValueError:
        return None
    return f"{dd:02d}.{mm:02d}.{year}"


def _names(zone: str) -> tuple[str, str]:
    parts = zone.split("<<", 1)
    surname = parts[0].replace("<", " ").strip()
    given = parts[1].replace("<", " ").strip() if len(parts) > 1 else ""
    return surname, given


def _parse_mrz(rows: list[str], today: date) -> dict | None:
    rows = [r.ljust(44, "<") if len(rows) == 2 and len(rows[0]) >= 40 else r for r in rows]
    td = None
    if len(rows) == 2 and len(rows[0]) >= 40:
        td, a, b = "TD3", rows[0][:44], rows[1][:44]
        names_zone, number, nat = a[5:44], b[0:9], b[10:13]
        dob, sex, exp = b[13:19], b[20], b[21:27]
        issuer, personal = a[2:5], b[28:42]
    elif len(rows) == 2 and 34 <= len(rows[0]) < 40:
        td, a, b = "TD2", rows[0][:36].ljust(36, "<"), rows[1][:36].ljust(36, "<")
        names_zone, number, nat = a[5:36], b[0:9], b[10:13]
        dob, sex, exp = b[13:19], b[20], b[21:27]
        issuer, personal = a[2:5], b[28:35]
    elif len(rows) == 3 and all(24 <= len(r) <= 34 for r in rows):
        td = "TD1"
        a, b, c = (r[:30].ljust(30, "<") for r in rows)
        number, issuer = a[5:14], a[2:5]
        dob, sex, exp, nat = b[0:6], b[7], b[8:14], b[15:18]
        names_zone, personal = c, a[15:30]
    else:
        return None
    surname, given = _names(names_zone.translate(_ALPHA_FIX) if False else names_zone)
    if not surname:
        return None
    sex = {"M": "M", "F": "F"}.get(sex, "X")
    return {
        "format": td,
        "document_code": rows[0][:2].replace("<", ""),
        "issuing_state": issuer.replace("<", ""),
        "surname": surname,
        "given_names": given,
        "document_number": number.replace("<", ""),
        "nationality": nat.replace("<", ""),
        "date_of_birth": _yymmdd(dob, expiry=False, today=today),
        "sex": sex,
        "date_of_expiry": _yymmdd(exp, expiry=True, today=today),
        "personal_number": personal.replace("<", "").strip(),
        "lines": rows,
    }


def _mrz_candidates(lines: list[OcrLine]) -> list[str]:
    rows = []
    for ln in sorted(lines, key=lambda x: (x.y1, x.x1)):
        compact = re.sub(r"\s+", "", ln.text.upper()).replace("«", "<").replace("‹", "<")
        if _MRZ_CHARS.match(compact) and compact.count("<") >= 2 and ln.center_y > 0:
            rows.append(compact)
    return rows


def _right_value(label: OcrLine, values: list[OcrLine]) -> OcrLine | None:
    best, best_gap = None, float("inf")
    for ln in values:
        same_row = abs(ln.center_y - label.center_y) <= max(label.height, ln.height) * 0.6
        gap = ln.x1 - label.x2
        if same_row and gap >= -4 and gap < best_gap and gap <= label.width * 6:
            best, best_gap = ln, gap
    return best


def extract_generic(lines: list[OcrLine], min_line_score: float = 0.3, today: date | None = None) -> GenericExtraction:
    today = today or date.today()
    lines = [ln for ln in lines if ln.score >= min_line_score and ln.text.strip()]
    result = GenericExtraction(line_count=len(lines))
    if not lines:
        return result

    # 1. zone MRZ
    rows = _mrz_candidates(lines)
    mrz = _parse_mrz(rows[-3:] if len(rows) >= 3 and all(len(r) <= 34 for r in rows[-3:]) else rows[-2:], today) if rows else None
    mrz_score = min((ln.score for ln in lines if re.sub(r"\s+", "", ln.text.upper()) in rows), default=0.0)
    if mrz:
        result.mrz = mrz
        for name in ("surname", "given_names", "date_of_birth", "sex", "date_of_expiry"):
            if mrz.get(name):
                result.fields[name] = RawField(mrz[name], mrz_score, "mrz")
        for name in ("nationality", "document_number", "issuing_state", "personal_number"):
            if mrz.get(name):
                result.extras["issuing_country" if name == "issuing_state" else name] = RawField(mrz[name], mrz_score, "mrz")

    # 2. étiquettes multilingues
    label_lines: dict[int, str] = {}
    for ln in lines:
        name = label_of(ln.text)
        if name:
            label_lines[id(ln)] = name
    values = [ln for ln in lines if id(ln) not in label_lines and id(ln) not in {id(x) for x in lines if x.text.upper().replace(" ", "") in rows}]
    used: set[int] = set()
    for ln in lines:
        name = label_lines.get(id(ln))
        if not name or name == "signature":
            continue
        target = result.fields if name in CORE_FIELDS else result.extras
        if name in target:
            continue
        inline = ln.text.split(":", 1)[1].strip() if ":" in ln.text else ""
        if inline and not label_of(inline):
            target[name] = RawField(inline, ln.score, "label")
            continue
        candidate = _right_value(ln, values) or _value_below(ln, values)
        if candidate is not None and id(candidate) not in used:
            used.add(id(candidate))
            target[name] = RawField(candidate.text.strip(), candidate.score, "label")

    # 3. repli : dates de naissance / expiration à partir des dates libres, sexe isolé
    if "sex" not in result.fields:
        for ln in values:
            if re.fullmatch(r"[MFH]", _norm(ln.text)) and len(_norm(ln.text)) == 1:
                result.fields["sex"] = RawField("F" if _norm(ln.text) == "F" else "M", ln.score, "inferred")
                used.add(id(ln))
                break

    read_core = [n for n in ("surname", "given_names", "date_of_birth") if n in result.fields]
    result.recognized = bool(result.mrz) or len(read_core) >= 2

    # 4. tout le reste : lignes lues non rattachées à un champ
    consumed = {_norm(f.text) for f in [*result.fields.values(), *result.extras.values()]}
    result.unlabeled = [
        ln
        for ln in sorted(lines, key=lambda x: (round(x.y1 / 12), x.x1))
        if id(ln) not in label_lines and _norm(ln.text) not in consumed and len(ln.text.strip()) > 1 and id(ln) not in used
        and ln.text.upper().replace(" ", "") not in rows
    ]
    return result


def build_other_data(extraction: GenericExtraction | None, lines: list[OcrLine], core_texts: set[str], min_line_score: float = 0.3) -> dict:
    """Tout ce qui a été lu et n'est pas l'un des champs principaux : champs complémentaires, MRZ, lignes libres."""
    extras = {
        name: {"value": f.text, "score": round(f.score, 4), "method": f.method}
        for name, f in (extraction.extras.items() if extraction else [])
    }
    if extraction is not None:
        free = extraction.unlabeled
    else:
        free = [
            ln
            for ln in sorted(lines, key=lambda x: (round(x.y1 / 12), x.x1))
            if ln.score >= min_line_score and len(ln.text.strip()) > 1 and _norm(ln.text) not in core_texts and not label_of(ln.text)
        ]
    free = [ln for ln in free if _norm(ln.text) not in core_texts]
    return {
        "fields": extras,
        "mrz": ({k: v for k, v in extraction.mrz.items() if k != "lines"} | {"lines": extraction.mrz["lines"]}) if extraction and extraction.mrz else None,
        "lines": [{"text": ln.text.strip(), "score": round(ln.score, 4)} for ln in free],
    }
