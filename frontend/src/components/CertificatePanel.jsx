export default function CertificatePanel({ certificate, onDownload }) {
  if (!certificate) {
    return (
      <div className="rounded-2xl bg-white/80 p-5 shadow-ledger">
        <p className="font-heading text-lg text-vault-ink">Digital Birth Certificate</p>
        <p className="mt-3 text-sm text-vault-ink/70">Run an analysis to generate certificate metadata.</p>
      </div>
    );
  }

  return (
    <div className="rounded-2xl bg-white/80 p-5 shadow-ledger">
      <p className="font-heading text-lg text-vault-ink">Digital Birth Certificate</p>
      <div className="mt-4 grid gap-2 text-sm text-vault-ink/80">
        <p>Asset UUID: {certificate.asset_uuid}</p>
        <p>Timestamp: {new Date(certificate.timestamp).toLocaleString()}</p>
        <p>TOF Level: {certificate.tof_level}</p>
        <p>HCS Score: {certificate.hcs_score}%</p>
        <p>Modality: {certificate.modality}</p>
      </div>
      <button
        type="button"
        onClick={onDownload}
        className="mt-5 rounded-xl bg-vault-brass px-4 py-2 text-sm font-semibold text-vault-ink transition hover:brightness-95"
      >
        Download Certificate
      </button>
    </div>
  );
}
