// SPDX-License-Identifier: Apache-2.0
/// Consumer/product journey timeline for one lot (the TrustQR experience).
/// Data is already redacted server-side (FR-SFT-16) — the app renders only.
import { useEffect, useState, type ReactNode } from 'react';
import { CircleCheck } from 'lucide-react';
import { useParams } from 'react-router-dom';
import { ApiException, type LotJourney } from '@soma/api-client';

import { useServices } from '../../state/app_state';
import { Screen } from '../../ui/screen';

type JourneyState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'data'; journey: LotJourney };

export function JourneyScreen(): ReactNode {
  const { lotRef = '' } = useParams<{ lotRef: string }>();
  const services = useServices();
  const [state, setState] = useState<JourneyState>({ status: 'loading' });

  useEffect(() => {
    let cancelled = false;
    setState({ status: 'loading' });
    services.api
      .getLotJourney(lotRef)
      .then((journey) => {
        if (!cancelled) setState({ status: 'data', journey });
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setState({
          status: 'error',
          message:
            error instanceof ApiException
              ? `Could not load journey: ${error.title}`
              : 'Could not load journey. Check your connection.',
        });
      });
    return () => {
      cancelled = true;
    };
  }, [services, lotRef]);

  return (
    <Screen title={`Journey · ${lotRef}`}>
      {state.status === 'loading' ? <div className="spinner" /> : null}
      {state.status === 'error' ? <p className="center-message">{state.message}</p> : null}
      {state.status === 'data' ? (
        <div className="timeline">
          {state.journey.events.map((event, index) => {
            const isLast = index === state.journey.events.length - 1;
            return (
              <div className="timeline-row" key={event.eventId}>
                <div className="timeline-marker">
                  <CircleCheck size={22} aria-hidden />
                  {!isLast ? <div className="timeline-line" /> : null}
                </div>
                <div className="timeline-card">
                  <h2>{event.label}</h2>
                  {event.organization !== '' ? <p className="meta">{event.organization}</p> : null}
                  {event.occurredAt !== '' ? <p className="meta">{event.occurredAt}</p> : null}
                  {Object.keys(event.summary).length > 0 ? (
                    <div className="chip-wrap">
                      {Object.entries(event.summary).map(([key, value]) => (
                        <span className="chip" key={key}>
                          {key}: {String(value)}
                        </span>
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      ) : null}
    </Screen>
  );
}
