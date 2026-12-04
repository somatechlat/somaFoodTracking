// SPDX-License-Identifier: Apache-2.0
/// API document shapes — mirror the SomaCommon contract (SFT-07, SFT-06 §2).
library;

/// One CTE type with its required KDEs (`GET /config/event-types`).
class EventTypeProfile {
  const EventTypeProfile({
    required this.cteType,
    required this.stage,
    required this.label,
    required this.requiredKdes,
    required this.conservesQuantity,
  });

  final String cteType;
  final String stage;
  final String label;
  final List<String> requiredKdes;
  final bool conservesQuantity;

  factory EventTypeProfile.fromJson(Map<String, dynamic> json) => EventTypeProfile(
        cteType: json['cte_type'] as String,
        stage: json['stage'] as String,
        label: json['label'] as String,
        requiredKdes: (json['required_kdes'] as List?)?.cast<String>() ?? const [],
        conservesQuantity: json['conserves_quantity'] as bool? ?? false,
      );
}

/// `202 Accepted` response of `POST /events`.
class EventAccepted {
  const EventAccepted({required this.eventId, required this.status});

  final String eventId;
  final String status;

  factory EventAccepted.fromJson(Map<String, dynamic> json) => EventAccepted(
        eventId: json['event_id'] as String,
        status: json['status'] as String? ?? 'accepted',
      );
}

class EventStatus {
  const EventStatus({required this.eventId, required this.status, required this.warnings});

  final String eventId;
  final String status; // accepted → validated → recorded → anchored → confirmed
  final List<String> warnings;

  factory EventStatus.fromJson(Map<String, dynamic> json) => EventStatus(
        eventId: json['event_id'] as String,
        status: json['status'] as String,
        warnings: (json['warnings'] as List?)?.cast<String>() ?? const [],
      );
}

/// One step of a lot journey (redacted consumer-safe event summary).
class JourneyEvent {
  const JourneyEvent({
    required this.eventId,
    required this.cteType,
    required this.label,
    required this.occurredAt,
    required this.organization,
    required this.location,
    required this.summary,
  });

  final String eventId;
  final String cteType;
  final String label;
  final String occurredAt;
  final String organization;
  final String location;
  final Map<String, dynamic> summary;

  factory JourneyEvent.fromJson(Map<String, dynamic> json) => JourneyEvent(
        eventId: json['event_id'] as String,
        cteType: json['cte_type'] as String,
        label: json['label'] as String? ?? json['cte_type'] as String,
        occurredAt: json['occurred_at'] as String? ?? '',
        organization: json['organization'] as String? ?? '',
        location: json['location'] as String? ?? '',
        summary: (json['summary'] as Map?)?.cast<String, dynamic>() ?? const {},
      );
}

/// `GET /lots/{ref}/journey` — the product journey behind a QR scan.
class LotJourney {
  const LotJourney({required this.lotRef, required this.product, required this.events});

  final String lotRef;
  final String product;
  final List<JourneyEvent> events;

  factory LotJourney.fromJson(Map<String, dynamic> json) => LotJourney(
        lotRef: json['lot_ref'] as String,
        product: json['product'] as String? ?? '',
        events: (json['events'] as List? ?? const [])
            .map((e) => JourneyEvent.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}
