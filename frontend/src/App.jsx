import { useEffect, useMemo, useState } from "react";

import CertificatePanel from "./components/CertificatePanel";
import ComparisonPanel from "./components/ComparisonPanel";
import DropZone from "./components/DropZone";
import OriginalityGauge from "./components/OriginalityGauge";
import { analyzeProvenance } from "./services/api";

function detectModality(file) {
  if (!file) {
    return "text";
  }

  const ext = file.name.toLowerCase().split(".").pop();
  if (["png", "jpg", "jpeg", "webp"].includes(ext)) return "image";
  if (["mp3", "wav", "flac", "ogg"].includes(ext)) return "audio";
  if (["py", "js", "ts", "java", "cpp"].includes(ext)) return "code";
  return "text";
}

async function toTextPreview(file) {
  if (!file) return "";
  return file.text();
}

export default function App() {
  const [originalFile, setOriginalFile] = useState(null);
  const [editedFile, setEditedFile] = useState(null);
  const [originalPreviewText, setOriginalPreviewText] = useState("");
  const [editedPreviewText, setEditedPreviewText] = useState("");
  const [certificate, setCertificate] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const modality = useMemo(() => detectModality(originalFile || editedFile), [originalFile, editedFile]);

  const originalPreviewUrl = useMemo(() => (originalFile ? URL.createObjectURL(originalFile) : ""), [originalFile]);
  const editedPreviewUrl = useMemo(() => (editedFile ? URL.createObjectURL(editedFile) : ""), [editedFile]);

  useEffect(() => {
    if (modality === "text" || modality === "code") {
      toTextPreview(originalFile).then(setOriginalPreviewText);
      toTextPreview(editedFile).then(setEditedPreviewText);
    } else {
      setOriginalPreviewText("");
      setEditedPreviewText("");
    }
  }, [originalFile, editedFile, modality]);

  useEffect(() => {
    return () => {
      if (originalPreviewUrl) URL.revokeObjectURL(originalPreviewUrl);
      if (editedPreviewUrl) URL.revokeObjectURL(editedPreviewUrl);
    };
  }, [originalPreviewUrl, editedPreviewUrl]);

  async function handleAnalyze() {
    if (!originalFile || !editedFile) {
      setError("Please provide both AI Original and User Edited files.");
      return;
    }

    if (detectModality(originalFile) !== detectModality(editedFile)) {
      setError("Both files must be the same modality.");
      return;
    }

    setBusy(true);
    setError("");

    try {
      const data = await analyzeProvenance(originalFile, editedFile);
      setCertificate(data.certificate);
    } catch (apiError) {
      setError(apiError?.response?.data?.detail || "Analysis failed.");
    } finally {
      setBusy(false);
    }
  }

  function handleDownloadCertificate() {
    if (!certificate) {
      return;
    }

    const blob = new Blob([JSON.stringify(certificate, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `certificate-${certificate.asset_uuid}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-[#f4efe6] via-[#dce6f1] to-[#f7f8fb] px-4 py-8 font-body text-vault-ink">
      <div className="mx-auto max-w-6xl">
        <header className="rounded-3xl bg-white/70 p-6 shadow-ledger backdrop-blur-sm">
          <p className="text-sm uppercase tracking-[0.2em] text-vault-cobalt">Fingerprint Vault</p>
          <h1 className="mt-2 font-heading text-3xl leading-tight sm:text-4xl">
            Multi-Modal IP Provenance & Licensing Dashboard
          </h1>
          <p className="mt-3 max-w-3xl text-sm text-vault-ink/75">
            Ingest AI-original and user-edited assets, compute robust fingerprints, calculate Human Contribution
            Score, and mint a JSON Digital Birth Certificate with Tiered Ownership Framework labels.
          </p>
        </header>

        <section className="mt-6 grid gap-4 md:grid-cols-2">
          <DropZone label="AI Original" file={originalFile} onFileChange={setOriginalFile} />
          <DropZone label="User Edited" file={editedFile} onFileChange={setEditedFile} />
        </section>

        <div className="mt-5 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleAnalyze}
            disabled={busy}
            className="rounded-xl bg-vault-cobalt px-5 py-2 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-60"
          >
            {busy ? "Analyzing..." : "Run Fingerprint & TOF Analysis"}
          </button>
          {error ? <p className="text-sm font-medium text-vault-ember">{error}</p> : null}
        </div>

        <section className="mt-6">
          <ComparisonPanel
            modality={modality}
            originalFile={originalFile}
            editedFile={editedFile}
            originalPreviewText={originalPreviewText}
            editedPreviewText={editedPreviewText}
            originalPreviewUrl={originalPreviewUrl}
            editedPreviewUrl={editedPreviewUrl}
          />
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-[1fr,1fr]">
          <OriginalityGauge score={certificate?.hcs_score || 0} />
          <CertificatePanel certificate={certificate} onDownload={handleDownloadCertificate} />
        </section>
      </div>
    </main>
  );
}
