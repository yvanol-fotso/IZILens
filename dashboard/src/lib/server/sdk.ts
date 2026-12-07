/** Clients prêts à l'emploi proposés au téléchargement dans l'espace développeur. */
export const SDK_PY = `"""Client Python IZI LENS : un fichier, une dépendance (pip install requests).

    from izilens import IziLens
    iz = IziLens("izl_test_...", "https://api.example.com/api/v1")
    case = iz.kyc("CM", "cni_cm", "recto.jpg", "verso.jpg", reference="ORDER-1")          # 1. KYC seul
    case = iz.kyc_liveness_video("CM", "cni_cm", "recto.jpg", "verso.jpg", "video.mp4")   # 2. KYC + vidéo
    link = iz.kyc_liveness_link("CM", "cni_cm", "recto.jpg", "verso.jpg", email="a@b.cm") # 3. KYC + lien / QR
    kyb  = iz.kyb("Acme SARL", "RC/DLA/2020/B/1234", "CM", "rccm.pdf")                    # 4. KYB
Les quatre scénarios sont indépendants. Chaque dossier débite des crédits (KYC 1, liveness 1, KYB 3).
"""
import time
import requests


class IziLensError(Exception):
    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code, self.message = status, code, message


class IziLens:
    def __init__(self, api_key, base_url, timeout=120):
        self.base, self.timeout = base_url.rstrip("/"), timeout
        self.s = requests.Session()
        self.s.headers["X-API-Key"] = api_key

    def _call(self, method, path, **kw):
        r = self.s.request(method, self.base + path, timeout=self.timeout, **kw)
        if r.status_code >= 400:
            try:
                e = r.json()["error"]
            except Exception:
                e = {"code": "HTTP_ERROR", "message": r.text[:200]}
            raise IziLensError(r.status_code, e.get("code"), e.get("message"))
        return r.json()

    @staticmethod
    def _f(path):
        return open(path, "rb")

    # --- lecture
    def coverage(self):
        return self._call("GET", "/kyc/coverage")

    def case(self, case_id):
        return self._call("GET", f"/kyc/cases/{case_id}")

    def result(self, case_id):
        return self._call("GET", f"/kyc/cases/{case_id}/result")

    def wait(self, case_id, until=("verified", "not_verified", "manual_review", "action_required", "failed", "in_progress"), timeout=180):
        end = time.time() + timeout
        while time.time() < end:
            c = self.case(case_id)
            if c["status"] in until:
                return c
            time.sleep(2)
        raise TimeoutError("Dossier toujours en cours d'analyse")

    # --- 1. KYC seul
    def kyc(self, country_code, document_type, front, back=None, reference=None, journey_code=None, **declared):
        files = {"front": self._f(front)}
        if back:
            files["back"] = self._f(back)
        data = {"country_code": country_code, "document_type": document_type}
        if reference:
            data["reference"] = reference
        if journey_code:
            data["journey_code"] = journey_code
        data.update({f"declared_{k}": v for k, v in declared.items()})
        return self._call("POST", "/kyc/cases", data=data, files=files)

    # --- 2. KYC + liveness par vidéo(s) déposée(s)
    def kyc_liveness_video(self, country_code, document_type, front, back, video, video2=None, **kw):
        created = self.kyc(country_code, document_type, front, back, journey_code="kyc_liveness", **kw)
        self.wait(created["id"], until=("in_progress", "manual_review", "failed"))
        files = {"video": self._f(video)}
        if video2:
            files["video_2"] = self._f(video2)
        return {"case": created, "liveness": self._call("POST", f"/kyc/cases/{created['id']}/liveness/video", files=files)}

    # --- 3. KYC + liveness par lien / QR code
    def kyc_liveness_link(self, country_code, document_type, front, back, email=None, language="fr", **kw):
        created = self.kyc(country_code, document_type, front, back, journey_code="kyc_liveness", **kw)
        self.wait(created["id"], until=("in_progress", "manual_review", "failed"))
        body = {"language": language}
        if email:
            body["email"] = email
        link = self._call("POST", f"/kyc/cases/{created['id']}/liveness", json=body)
        return {"case": created, "link": link}  # link["url"] et link["qr_svg"] à transmettre à la personne

    def liveness_status(self, case_id):
        return self._call("GET", f"/kyc/cases/{case_id}/liveness")

    # --- 4. KYB
    def kyb(self, company_name, registration_number, country_code, registration_certificate, **fields):
        files = {"registration_certificate": self._f(registration_certificate)}
        data = {"company_name": company_name, "registration_number": registration_number, "country_code": country_code}
        data.update({k: v for k, v in fields.items() if v is not None})
        return self._call("POST", "/kyb/cases", data=data, files=files)

    def kyb_case(self, case_id):
        return self._call("GET", f"/kyb/cases/{case_id}")
`;

export const SDK_JS = `// Client JavaScript IZI LENS (Node 18+, aucune dépendance).
//   import { IziLens } from './izilens.mjs';
//   const iz = new IziLens('izl_test_...', 'https://api.example.com/api/v1');
// Les quatre scénarios sont indépendants : kyc, kycLivenessVideo, kycLivenessLink, kyb.
import { readFile } from 'node:fs/promises';
import { basename } from 'node:path';

export class IziLensError extends Error {
	constructor(status, code, message) { super(\`\${status} \${code}: \${message}\`); this.status = status; this.code = code; }
}

export class IziLens {
	constructor(apiKey, baseUrl) { this.key = apiKey; this.base = baseUrl.replace(/\\/$/, ''); }

	async #call(method, path, { form, json } = {}) {
		const headers = { 'X-API-Key': this.key };
		if (json) headers['Content-Type'] = 'application/json';
		const res = await fetch(this.base + path, { method, headers, body: form ?? (json ? JSON.stringify(json) : undefined) });
		const body = await res.json().catch(() => ({}));
		if (!res.ok) throw new IziLensError(res.status, body?.error?.code, body?.error?.message);
		return body;
	}
	static async #file(form, name, path) { form.append(name, new Blob([await readFile(path)]), basename(path)); }

	coverage() { return this.#call('GET', '/kyc/coverage'); }
	case(id) { return this.#call('GET', \`/kyc/cases/\${id}\`); }
	result(id) { return this.#call('GET', \`/kyc/cases/\${id}/result\`); }
	async wait(id, until = ['in_progress', 'manual_review', 'verified', 'not_verified', 'action_required', 'failed'], timeoutMs = 180000) {
		const end = Date.now() + timeoutMs;
		while (Date.now() < end) { const c = await this.case(id); if (until.includes(c.status)) return c; await new Promise((r) => setTimeout(r, 2000)); }
		throw new Error('Dossier toujours en cours d’analyse');
	}

	// 1. KYC seul
	async kyc({ country, documentType, front, back, reference, journeyCode, declared = {} }) {
		const f = new FormData();
		f.set('country_code', country); f.set('document_type', documentType);
		if (reference) f.set('reference', reference);
		if (journeyCode) f.set('journey_code', journeyCode);
		for (const [k, v] of Object.entries(declared)) f.set(\`declared_\${k}\`, v);
		await IziLens.#file(f, 'front', front);
		if (back) await IziLens.#file(f, 'back', back);
		return this.#call('POST', '/kyc/cases', { form: f });
	}
	// 2. KYC + vidéo(s)
	async kycLivenessVideo({ video, video2, ...doc }) {
		const created = await this.kyc({ ...doc, journeyCode: 'kyc_liveness' });
		await this.wait(created.id, ['in_progress', 'manual_review', 'failed']);
		const f = new FormData(); await IziLens.#file(f, 'video', video); if (video2) await IziLens.#file(f, 'video_2', video2);
		return { case: created, liveness: await this.#call('POST', \`/kyc/cases/\${created.id}/liveness/video\`, { form: f }) };
	}
	// 3. KYC + lien / QR code
	async kycLivenessLink({ email, language = 'fr', ...doc }) {
		const created = await this.kyc({ ...doc, journeyCode: 'kyc_liveness' });
		await this.wait(created.id, ['in_progress', 'manual_review', 'failed']);
		const link = await this.#call('POST', \`/kyc/cases/\${created.id}/liveness\`, { json: { language, ...(email ? { email } : {}) } });
		return { case: created, link };
	}
	livenessStatus(id) { return this.#call('GET', \`/kyc/cases/\${id}/liveness\`); }
	// 4. KYB
	async kyb({ companyName, registrationNumber, country, registrationCertificate, ...fields }) {
		const f = new FormData();
		f.set('company_name', companyName); f.set('registration_number', registrationNumber); f.set('country_code', country);
		for (const [k, v] of Object.entries(fields)) if (v != null) f.set(k, v);
		await IziLens.#file(f, 'registration_certificate', registrationCertificate);
		return this.#call('POST', '/kyb/cases', { form: f });
	}
	kybCase(id) { return this.#call('GET', \`/kyb/cases/\${id}\`); }
}
`;
