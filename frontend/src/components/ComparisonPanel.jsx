function FilePreview({ label, file, previewText, previewUrl, modality }) {
  return (
    <div className="rounded-2xl bg-white/80 p-4 shadow-ledger">
      <p className="font-heading text-base text-vault-ink">{label}</p>
      <p className="mt-1 text-xs text-vault-ink/60">{file?.name || "No file"}</p>

      <div className="mt-3 min-h-48 rounded-xl bg-vault-mist/60 p-3">
        {modality === "image" && previewUrl ? (
          <img src={previewUrl} alt={label} className="max-h-64 w-full rounded-lg object-contain" />
        ) : null}

        {modality === "audio" && previewUrl ? <audio controls src={previewUrl} className="w-full" /> : null}

        {(modality === "text" || modality === "code") && previewText ? (
          <pre className="overflow-x-auto whitespace-pre-wrap text-xs text-vault-ink">{previewText}</pre>
        ) : null}
      </div>
    </div>
  );
}

export default function ComparisonPanel({
  modality,
  originalFile,
  editedFile,
  originalPreviewText,
  editedPreviewText,
  originalPreviewUrl,
  editedPreviewUrl
}) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <FilePreview
        label="AI Original"
        file={originalFile}
        previewText={originalPreviewText}
        previewUrl={originalPreviewUrl}
        modality={modality}
      />
      <FilePreview
        label="User Edited"
        file={editedFile}
        previewText={editedPreviewText}
        previewUrl={editedPreviewUrl}
        modality={modality}
      />
    </div>
  );
}
