import { useMemo } from "react";

const ACCEPTED = ".txt,.py,.png,.jpg,.jpeg,.webp,.mp3,.wav,.flac,.ogg";

export default function DropZone({ label, file, onFileChange }) {
  const fileName = useMemo(() => (file ? file.name : "No file selected"), [file]);

  function handleDrop(event) {
    event.preventDefault();
    const dropped = event.dataTransfer.files?.[0];
    if (dropped) {
      onFileChange(dropped);
    }
  }

  function handleInput(event) {
    const picked = event.target.files?.[0];
    if (picked) {
      onFileChange(picked);
    }
  }

  return (
    <div
      onDragOver={(event) => event.preventDefault()}
      onDrop={handleDrop}
      className="rounded-2xl border-2 border-dashed border-vault-cobalt/40 bg-white/70 p-5 shadow-ledger"
    >
      <p className="font-heading text-lg text-vault-ink">{label}</p>
      <label className="mt-3 block cursor-pointer rounded-xl bg-vault-mist px-4 py-6 text-center transition hover:bg-vault-cobalt/10">
        <input type="file" accept={ACCEPTED} className="hidden" onChange={handleInput} />
        <span className="text-sm text-vault-ink/80">Drag and drop or click to upload</span>
      </label>
      <p className="mt-3 truncate text-xs text-vault-ink/70">{fileName}</p>
    </div>
  );
}
