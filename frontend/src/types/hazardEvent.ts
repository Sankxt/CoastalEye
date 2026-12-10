// ============================================================
// HAZARD TYPES
// ============================================================

export type HazardType =
    | "CYCLONE"
    | "COASTAL_FLOOD"
    | "HIGH_WAVE"
    | "HIGH_TIDE"
    | "ROUGH_SEA"
    | "OIL_SPILL"
    | "FLOATING_DEBRIS"
    | "STRONG_WINDS"
    | "STORM_SURGE"
    | "TSUNAMI"
    | "EROSION"
    | "OTHER";


// ============================================================
// SEVERITY LEVEL
// ============================================================

export type SeverityLevel =
    | "LOW"
    | "MEDIUM"
    | "HIGH"
    | "EXTREME";


// ============================================================
// EVENT STATUS
// ============================================================

export type EventStatus =
    | "DETECTED"
    | "UNDER_REVIEW"
    | "VERIFIED"
    | "REJECTED";


// ============================================================
// EVENT SOURCE MEDIA
// ============================================================

export interface EventSourceMedia {
    id: number;

    /**
     * URL of the uploaded image/video.
     *
     * Example:
     * /static/9_1000_F_example.jpg
     */
    media_url: string;

    /**
     * Media type.
     *
     * Expected values:
     * IMAGE
     * VIDEO
     */
    media_type: string;

    /**
     * Whether the backend detected this media
     * as a duplicate.
     */
    is_duplicate: boolean;

    created_at: string;
}


// ============================================================
// HAZARD EVENT
// ============================================================

export interface HazardEvent {
    id: number;

    hazard_type: HazardType;
    severity: SeverityLevel;

    latitude: number;
    longitude: number;

    location_name: string | null;

    confidence_score: number;
    source_count: number;

    title: string;
    description: string | null;

    status: EventStatus;

    start_time: string | null;
    last_updated: string;
    created_at: string;
}


// ============================================================
// EVENT SOURCE
// ============================================================

export interface EventSource {
    id: number;

    event_id: number;

    /**
     * Examples:
     * HAZARD_REPORT
     * SOCIAL_MEDIA
     */
    source_type: string;

    /**
     * ID of the original source.
     *
     * For HAZARD_REPORT this corresponds to
     * the HazardReport ID.
     */
    source_id: number;

    confidence_score: number;

    evidence_note: string | null;

    created_at: string;

    /**
     * Images/videos attached to this evidence source.
     *
     * Social-media sources may have an empty array.
     */
    media: EventSourceMedia[];
}


// ============================================================
// HAZARD EVENT DETAIL
// ============================================================

export interface HazardEventDetail extends HazardEvent {
    sources: EventSource[];
}