// SPDX-License-Identifier: Apache-2.0
/// QR scan → journey. Resolves GS1 Digital Link style codes
/// (`…/01/{gtin}/10/{lot}`) and plain lot codes to the journey screen.
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';

import { lotFromCode } from './lot_from_code';
import { Screen } from '../../ui/screen';

interface CameraControls {
  stop(): void;
}

function cameraErrorName(error: unknown): string {
  const name = error instanceof Error ? error.name : '';
  switch (name) {
    case 'NotAllowedError':
    case 'SecurityError':
      return 'permissionDenied';
    case 'NotFoundError':
    case 'OverconstrainedError':
      return 'cameraNotFound';
    default:
      return 'cameraFailure';
  }
}

export function ScanScreen(): ReactNode {
  const navigate = useNavigate();
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const handledRef = useRef(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [manualLot, setManualLot] = useState('');

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    let controls: CameraControls | undefined;
    let cancelled = false;

    // The camera scanner loads on demand — the offline shell stays lean and a
    // device without a camera never downloads it.
    void (async () => {
      try {
        const { BrowserMultiFormatReader } = await import('@zxing/browser');
        if (cancelled) return;
        const reader = new BrowserMultiFormatReader();
        controls = (await reader.decodeFromVideoDevice(undefined, video, (result) => {
          if (handledRef.current || !result) return;
          const lot = lotFromCode(result.getText());
          if (lot !== null) {
            handledRef.current = true;
            navigate(`/journey/${lot}`, { replace: true });
          }
        })) as CameraControls;
        if (cancelled) controls.stop();
      } catch (error) {
        if (!cancelled) {
          setCameraError(
            `Camera unavailable (${cameraErrorName(error)}).\n` +
              'Enter the lot code manually below.',
          );
        }
      }
    })();

    return () => {
      cancelled = true;
      controls?.stop();
    };
  }, [navigate]);

  function trace(event: FormEvent): void {
    event.preventDefault();
    navigate(`/journey/${manualLot.trim()}`, { replace: true });
  }

  return (
    <Screen title="Scan product QR">
      <div>
        {cameraError !== null ? (
          <p className="center-message" style={{ whiteSpace: 'pre-line' }}>
            {cameraError}
          </p>
        ) : (
          <video ref={videoRef} className="scan-preview" muted playsInline />
        )}
      </div>
      <form className="manual-row" style={{ marginTop: 16 }} onSubmit={trace}>
        <div className="field">
          <label htmlFor="scan-lot">Lot code</label>
          <input
            id="scan-lot"
            value={manualLot}
            onChange={(event) => setManualLot(event.target.value)}
          />
        </div>
        <button type="submit" className="button-filled">
          Trace
        </button>
      </form>
    </Screen>
  );
}
