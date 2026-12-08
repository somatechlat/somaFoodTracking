// SPDX-License-Identifier: Apache-2.0
/// API document shapes — mirror the SomaCommon contract (SFT-07, SFT-06 §2).
///
/// Parsing follows the Dart contracts exactly: a present-but-malformed field
/// throws, an absent optional field falls back to the same defaults.

export type JsonMap = Record<string, unknown>;

export function asString(value: unknown): string {
  if (typeof value !== 'string') throw new TypeError('expected string');
  return value;
}

export function asOptionalString(value: unknown): string | undefined {
  return value === undefined || value === null ? undefined : asString(value);
}

export function asBool(value: unknown): boolean {
  if (typeof value !== 'boolean') throw new TypeError('expected bool');
  return value;
}

export function asMap(value: unknown): JsonMap {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    throw new TypeError('expected map');
  }
  return value as JsonMap;
}

export function asList(value: unknown): unknown[] {
  if (!Array.isArray(value)) throw new TypeError('expected list');
  return value;
}

/// One CTE type with its required KDEs (`GET /config/event-types`).
export class EventTypeProfile {
  readonly cteType: string;
  readonly stage: string;
  readonly label: string;
  readonly requiredKdes: string[];
  readonly conservesQuantity: boolean;

  constructor(init: {
    cteType: string;
    stage: string;
    label: string;
    requiredKdes: string[];
    conservesQuantity: boolean;
  }) {
    this.cteType = init.cteType;
    this.stage = init.stage;
    this.label = init.label;
    this.requiredKdes = init.requiredKdes;
    this.conservesQuantity = init.conservesQuantity;
  }

  static fromJson(json: JsonMap): EventTypeProfile {
    const requiredKdes = json['required_kdes'];
    return new EventTypeProfile({
      cteType: asString(json['cte_type']),
      stage: asString(json['stage']),
      label: asString(json['label']),
      requiredKdes:
        requiredKdes === undefined || requiredKdes === null
          ? []
          : asList(requiredKdes).map(asString),
      conservesQuantity:
        json['conserves_quantity'] === undefined || json['conserves_quantity'] === null
          ? false
          : asBool(json['conserves_quantity']),
    });
  }
}

/// `202 Accepted` response of `POST /events`.
export class EventAccepted {
  readonly eventId: string;
  readonly status: string;

  constructor(init: { eventId: string; status: string }) {
    this.eventId = init.eventId;
    this.status = init.status;
  }

  static fromJson(json: JsonMap): EventAccepted {
    return new EventAccepted({
      eventId: asString(json['event_id']),
      status: asOptionalString(json['status']) ?? 'accepted',
    });
  }
}

export class EventStatus {
  readonly eventId: string;
  readonly status: string; // accepted → validated → recorded → anchored → confirmed
  readonly warnings: string[];

  constructor(init: { eventId: string; status: string; warnings: string[] }) {
    this.eventId = init.eventId;
    this.status = init.status;
    this.warnings = init.warnings;
  }

  static fromJson(json: JsonMap): EventStatus {
    const warnings = json['warnings'];
    return new EventStatus({
      eventId: asString(json['event_id']),
      status: asString(json['status']),
      warnings:
        warnings === undefined || warnings === null ? [] : asList(warnings).map(asString),
    });
  }
}

/// One step of a lot journey (redacted consumer-safe event summary).
export class JourneyEvent {
  readonly eventId: string;
  readonly cteType: string;
  readonly label: string;
  readonly occurredAt: string;
  readonly organization: string;
  readonly location: string;
  readonly summary: JsonMap;

  constructor(init: {
    eventId: string;
    cteType: string;
    label: string;
    occurredAt: string;
    organization: string;
    location: string;
    summary: JsonMap;
  }) {
    this.eventId = init.eventId;
    this.cteType = init.cteType;
    this.label = init.label;
    this.occurredAt = init.occurredAt;
    this.organization = init.organization;
    this.location = init.location;
    this.summary = init.summary;
  }

  static fromJson(json: JsonMap): JourneyEvent {
    const cteType = asString(json['cte_type']);
    return new JourneyEvent({
      eventId: asString(json['event_id']),
      cteType,
      label: asOptionalString(json['label']) ?? cteType,
      occurredAt: asOptionalString(json['occurred_at']) ?? '',
      organization: asOptionalString(json['organization']) ?? '',
      location: asOptionalString(json['location']) ?? '',
      summary:
        json['summary'] === undefined || json['summary'] === null ? {} : asMap(json['summary']),
    });
  }
}

/// `GET /lots/{ref}/journey` — the product journey behind a QR scan.
export class LotJourney {
  readonly lotRef: string;
  readonly product: string;
  readonly events: JourneyEvent[];

  constructor(init: { lotRef: string; product: string; events: JourneyEvent[] }) {
    this.lotRef = init.lotRef;
    this.product = init.product;
    this.events = init.events;
  }

  static fromJson(json: JsonMap): LotJourney {
    const events = json['events'];
    return new LotJourney({
      lotRef: asString(json['lot_ref']),
      product: asOptionalString(json['product']) ?? '',
      events:
        events === undefined || events === null
          ? []
          : asList(events).map((e) => JourneyEvent.fromJson(asMap(e))),
    });
  }
}
