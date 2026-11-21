import React, { useState } from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { ShieldCheck, Lock, Unlock } from 'lucide-react';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';

export interface AdminAuthGateProps {
  isAuthenticated: boolean;
  onAuthenticate: (secret: string) => boolean;
  onLock: () => void;
}

export const AdminAuthGate: React.FC<AdminAuthGateProps> = ({
  isAuthenticated,
  onAuthenticate,
  onLock,
}) => {
  const [secretInput, setSecretInput] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleAuthSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!secretInput.trim()) {
      setError('Please provide the sysusr administrator secret.');
      return;
    }
    const ok = onAuthenticate(secretInput.trim());
    if (!ok) {
      setError('Invalid sysusr secret. Access denied.');
    } else {
      setError(null);
      setSecretInput('');
    }
  };

  return (
    <Card className="border-border-subtle/80">
      <CardHeader>
        <CardTitle>
          <ShieldCheck className="w-4 h-4 text-accent-blue" />
          <span>System User (sysusr) Authorization Gate</span>
        </CardTitle>
        <span className="text-xs text-text-muted font-mono">
          Security: In-Memory Token Gate
        </span>
      </CardHeader>
      <CardContent>
        {isAuthenticated ? (
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-lg bg-accent-green/10 border border-accent-green/30">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-accent-green/20 flex items-center justify-center text-accent-green shrink-0">
                <Unlock className="w-5 h-5" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-text-primary">
                  Authenticated as sysusr
                </h4>
                <p className="text-xs text-text-secondary">
                  Privileged destructive actions unlocked. Secret held in component memory.
                </p>
              </div>
            </div>
            <Button variant="outline" size="sm" onClick={onLock} icon={<Lock className="w-3.5 h-3.5" />}>
              Lock Session
            </Button>
          </div>
        ) : (
          <form onSubmit={handleAuthSubmit} className="space-y-4 max-w-xl">
            <p className="text-xs text-text-secondary leading-relaxed">
              Enter the <code className="text-accent-teal font-mono">SYSUSR_ADMIN_SECRET</code> configured in your environment to unlock dry-run estimations and force-delete operations.
            </p>
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="flex-1">
                <Input
                  type="password"
                  placeholder="Enter sysusr secret (e.g. sysusr_admin_secret_key_2026)"
                  value={secretInput}
                  onChange={(e) => {
                    setSecretInput(e.target.value);
                    if (error) setError(null);
                  }}
                  error={error || undefined}
                />
              </div>
              <Button type="submit" variant="primary" icon={<Unlock className="w-4 h-4" />}>
                Unlock Console
              </Button>
            </div>
          </form>
        )}
      </CardContent>
    </Card>
  );
};
