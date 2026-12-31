import { Check, Copy, Download } from 'lucide-react';
import { useState } from 'react';
import type { ComplaintDraft } from '../../types/api';
import { Modal } from '../../components/ui/Modal';
import { StickerButton } from '../../components/ui/StickerButton';

export function ComplaintDraftModal({
  open,
  onClose,
  draft,
  loading,
}: {
  open: boolean;
  onClose: () => void;
  draft: ComplaintDraft | null;
  loading: boolean;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!draft) return;
    await navigator.clipboard.writeText(draft.text);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    if (!draft) return;
    const blob = new Blob([draft.text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `paisakavach-draft-${draft.case_id}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Modal open={open} onClose={onClose} title="Draft complaint summary" maxWidthClass="max-w-2xl">
      <div className="mb-3 rounded-xl border-2 border-[#17245C] bg-[#FFF7D6] px-3.5 py-2.5 text-xs font-bold text-[#7A4B00]">
        DRAFT ONLY — Not sent to any bank, police department, or portal. Verify real bank UTRs
        before filing through official channels (e.g., 1930 or cybercrime.gov.in).
      </div>
      {loading ? (
        <p className="py-6 text-center text-sm font-bold text-[#465384]">Generating draft…</p>
      ) : draft ? (
        <>
          <pre className="max-h-[50vh] overflow-auto whitespace-pre-wrap rounded-2xl border-2 border-[#17245C] bg-[#F3F9FF] p-4 font-mono text-xs leading-relaxed text-[#17245C]">
            {draft.text}
          </pre>
          <div className="mt-4 flex flex-wrap justify-end gap-2.5">
            <StickerButton variant="white" onClick={handleCopy}>
              {copied ? <Check className="h-4 w-4 text-[#16B978]" /> : <Copy className="h-4 w-4" />}
              <span>{copied ? 'Copied' : 'Copy text'}</span>
            </StickerButton>
            <StickerButton variant="yellow" onClick={handleDownload}>
              <Download className="h-4 w-4" />
              <span>Download .txt</span>
            </StickerButton>
          </div>
        </>
      ) : (
        <p className="py-4 text-sm font-semibold text-[#9E1C13]">Could not generate draft.</p>
      )}
    </Modal>
  );
}
