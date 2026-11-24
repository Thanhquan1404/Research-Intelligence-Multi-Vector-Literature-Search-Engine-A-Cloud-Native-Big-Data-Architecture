import React, { useState } from 'react';
import { Modal } from '../../components/ui/Modal';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { AlertTriangle, Trash2 } from 'lucide-react';
import { PurgeTier } from '../../types/purge.types';

export interface PurgeConfirmModalProps {
  isOpen: boolean;
  tier: PurgeTier;
  reclaimBytesText: string;
  onClose: () => void;
  onConfirm: () => void;
  isExecuting?: boolean;
}

export const PurgeConfirmModal: React.FC<PurgeConfirmModalProps> = ({
  isOpen,
  tier,
  reclaimBytesText,
  onClose,
  onConfirm,
  isExecuting = false,
}) => {
  const [phraseInput, setPhraseInput] = useState('');
  const REQUIRED_PHRASE = 'CONFIRM_PURGE';
  const isMatch = phraseInput.trim() === REQUIRED_PHRASE;

  const handleExecute = () => {
    if (isMatch) {
      onConfirm();
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={
        <>
          <AlertTriangle className="w-5 h-5 text-accent-red" />
          <span>Confirm Irreversible Purge</span>
        </>
      }
      footer={
        <>
          <Button variant="outline" onClick={onClose} disabled={isExecuting}>
            Cancel
          </Button>
          <Button
            variant="destructive"
            onClick={handleExecute}
            disabled={!isMatch || isExecuting}
            isLoading={isExecuting}
            icon={<Trash2 className="w-4 h-4" />}
          >
            Force Delete Now
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <div className="p-3.5 rounded-lg bg-accent-red/10 border border-accent-red/30 text-xs text-red-200 leading-relaxed">
          <p className="font-semibold text-accent-red mb-1">
            PERMANENT DATA LOSS WARNING
          </p>
          You are about to force-delete data for tier <strong className="text-white">{tier}</strong>, permanently reclaiming <strong className="text-white">{reclaimBytesText}</strong> from the distributed lakehouse.
        </div>

        <div className="space-y-2">
          <p className="text-xs text-text-secondary">
            To confirm execution, type <code className="px-1.5 py-0.5 rounded bg-black/40 font-mono text-white font-bold">CONFIRM_PURGE</code> below:
          </p>
          <Input
            value={phraseInput}
            onChange={(e) => setPhraseInput(e.target.value)}
            placeholder="Type 'CONFIRM_PURGE'"
            autoFocus
          />
        </div>
      </div>
    </Modal>
  );
};
