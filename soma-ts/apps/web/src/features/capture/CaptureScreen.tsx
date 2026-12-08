// SPDX-License-Identifier: Apache-2.0
/// Field capture: a form generated **from the server's CTE/KDE catalog**
/// (`GET /config/event-types`). One form engine covers every CTE type — adding
/// a CTE type or KDE needs zero app changes (SFT-06 §3).
import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import { ApiClient, type EventTypeProfile } from '@soma/api-client';
import { QueuedEvent, SyncQueue } from '@soma/sync';

import { useServices } from '../../state/app_state';
import { Screen } from '../../ui/screen';
import { useToast } from '../../ui/toast';

export function CaptureScreen(): ReactNode {
  const services = useServices();
  const navigate = useNavigate();
  const toast = useToast();

  const [profiles, setProfiles] = useState<EventTypeProfile[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [selected, setSelected] = useState<EventTypeProfile | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [kdeErrors, setKdeErrors] = useState<Record<string, boolean>>({});
  const [lotInput, setLotInput] = useState('');
  const [lotOutput, setLotOutput] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    services.api
      .getEventTypes()
      .then((list) => {
        if (!cancelled) setProfiles(list);
      })
      .catch(() => {
        if (!cancelled) setLoadError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [services]);

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (!selected) return;
    const errors: Record<string, boolean> = {};
    for (const kde of selected.requiredKdes) {
      if ((values[kde] ?? '').trim() === '') errors[kde] = true;
    }
    setKdeErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setSubmitting(true);
    const envelope: Record<string, unknown> = {
      cte_type: selected.cteType,
      occurred_at: new Date().toISOString(),
      kdes: { ...values },
      inputs: [
        ...(lotInput.trim() !== ''
          ? [{ lot_ref: lotInput.trim(), qty: 1, uom: 'unit' }]
          : []),
      ],
      outputs: [
        ...(lotOutput.trim() !== ''
          ? [{ lot_ref: lotOutput.trim(), qty: 1, uom: 'unit' }]
          : []),
      ],
      source: { system: 'mobile', model: 'capture_screen' },
    };
    const key = ApiClient.newIdempotencyKey();

    try {
      await services.api.postEvent(envelope, { idempotencyKey: key });
      toast('Event recorded');
      navigate('/', { replace: true });
    } catch {
      // Offline: queue with a stable idempotency key; flush retries safely.
      const queue = await SyncQueue.load();
      const accepted = await queue.enqueue(
        new QueuedEvent({ idempotencyKey: key, envelope, queuedAt: new Date() }),
      );
      toast(
        accepted
          ? 'Offline — event queued and will sync automatically'
          : 'Offline and the sync queue is full — this event was NOT ' +
              'queued. Reconnect to sync, then record it again.',
      );
      navigate('/', { replace: true });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Screen title="Capture event">
      {loadError ? (
        <p className="center-message">
          Could not load event types (offline?). Queued capture is available when the catalog is
          cached.
        </p>
      ) : profiles === null ? (
        <div className="spinner" />
      ) : (
        <form
          className="form"
          onSubmit={(event) => {
            void submit(event);
          }}
        >
          <div className="field">
            <label htmlFor="capture-cte">Event type (CTE)</label>
            <select
              id="capture-cte"
              value={selected ? selected.cteType : ''}
              onChange={(event) => {
                const next =
                  profiles.find((p) => p.cteType === event.target.value) ?? null;
                setSelected(next);
                setValues({});
                setKdeErrors({});
              }}
            >
              <option value="" />
              {profiles.map((profile) => (
                <option key={profile.cteType} value={profile.cteType}>
                  {profile.label}
                </option>
              ))}
            </select>
          </div>

          {selected ? (
            <>
              <div className="field">
                <label htmlFor="capture-lot-in">Input lot ref (optional)</label>
                <input
                  id="capture-lot-in"
                  value={lotInput}
                  onChange={(event) => setLotInput(event.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="capture-lot-out">Output lot ref (optional)</label>
                <input
                  id="capture-lot-out"
                  value={lotOutput}
                  onChange={(event) => setLotOutput(event.target.value)}
                />
              </div>
              {selected.requiredKdes.map((kde) => (
                <div className="field" key={kde}>
                  <label htmlFor={`capture-${kde}`}>{kde.split('_').join(' ')}</label>
                  <input
                    id={`capture-${kde}`}
                    value={values[kde] ?? ''}
                    onChange={(event) =>
                      setValues((prev) => ({ ...prev, [kde]: event.target.value }))
                    }
                  />
                  {kdeErrors[kde] ? <span className="field-error">Required KDE</span> : null}
                </div>
              ))}
              <button type="submit" className="button-filled" disabled={submitting}>
                {submitting ? 'Submitting…' : 'Record event'}
              </button>
            </>
          ) : null}
        </form>
      )}
    </Screen>
  );
}
