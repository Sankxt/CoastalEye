import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
    API_BASE_URL,
    getNearbyHazardEvents,
    getMonitoringLocation,
    getMyReports,
    logout,
    saveMonitoringLocation,
} from "../services/api";
import type { HazardEvent } from "../types/hazardEvent";
import "./CitizenDashboard.css";
import ReportHazard from "./ReportHazard";
import HazardMap from "./HazardMap";
import MultiHazardPredictionCard from "./MultiHazardPredictionCard";

interface CitizenDashboardProps {
    user: {
        user_id: number;
        email: string;
        role: string;
    };
}

interface UserLocation {
    latitude: number;
    longitude: number;
    accuracy?: number;
    source: "GPS" | "MANUAL";
}

interface ReportMedia {
    id: number;
    media_url: string;
    media_type: string;
    is_duplicate: boolean;
    created_at: string;
}

interface CitizenReport {
    id: number;
    hazard_type: string;
    severity: string;
    description: string;
    latitude: number;
    longitude: number;
    location_name: string | null;
    status: string;
    ai_confidence_score: number | null;
    crowd_confidence_score: number | null;
    weather_validated: boolean;
    coins_rewarded: number;
    moderator_notes: string | null;
    verification_processing_status?: string | null;
    verification_result?: {
        assessment_score?: number | null;
        assessment_category?: string;
        recommendation?: string;
        score_label?: string;
    } | null;
    created_at: string;
    updated_at: string | null;
    media: ReportMedia[];
}

function getMediaUrl(mediaUrl: string): string {
    if (
        mediaUrl.startsWith("http://") ||
        mediaUrl.startsWith("https://")
    ) {
        return mediaUrl;
    }

    if (mediaUrl.startsWith("/")) {
        return `${API_BASE_URL}${mediaUrl}`;
    }

    return `${API_BASE_URL}/${mediaUrl}`;
}


interface ReportStatusInfo {
    label: string;
    icon: string;
    message: string;
    tone: string;
    currentStep: number;
    final: boolean;
    rejected: boolean;
}

function getReportStatusInfo(status: string): ReportStatusInfo {
    const normalized = status.toUpperCase();

    switch (normalized) {
        case "VERIFIED":
            return {
                label: "Verified",
                icon: "🟢",
                message:
                    "Your report has been verified and can contribute to CoastalEye hazard monitoring.",
                tone: "#15803d",
                currentStep: 3,
                final: true,
                rejected: false,
            };

        case "REJECTED":
            return {
                label: "Rejected",
                icon: "🔴",
                message:
                    "Your report was reviewed and was not accepted as a verified hazard report.",
                tone: "#dc2626",
                currentStep: 3,
                final: true,
                rejected: true,
            };

        case "NEEDS_HUMAN_REVIEW":
            return {
                label: "Human Review",
                icon: "🟠",
                message:
                    "Your report has been flagged for human verification by the moderation team.",
                tone: "#ea580c",
                currentStep: 2,
                final: false,
                rejected: false,
            };

        case "UNDER_REVIEW":
            return {
                label: "Under Review",
                icon: "🟠",
                message:
                    "Your report is currently being reviewed by the CoastalEye moderation system/team.",
                tone: "#ea580c",
                currentStep: 2,
                final: false,
                rejected: false,
            };

        case "PROCESSING":
        case "AI_PROCESSING":
        case "PENDING_VERIFICATION":
        case "DETECTED":
            return {
                label: "Processing",
                icon: "🔵",
                message:
                    "CoastalEye has received your report and detected a possible hazard. Verification is in progress.",
                tone: "#2563eb",
                currentStep: 1,
                final: false,
                rejected: false,
            };

        case "SUBMITTED":
        default:
            return {
                label: "Submitted",
                icon: "🟡",
                message:
                    "Your report has been received. CoastalEye will process and verify the submitted information.",
                tone: "#ca8a04",
                currentStep: 0,
                final: false,
                rejected: false,
            };
    }
}

function getReportTimelineSteps(status: string) {
    const statusInfo = getReportStatusInfo(status);

    return [
        {
            label: "Submitted",
            description: "Report received",
        },
        {
            label: "AI Analysis",
            description: "Automated verification",
        },
        {
            label: "Human Review",
            description: "Moderator verification",
        },
        {
            label: statusInfo.rejected ? "Rejected" : "Verified",
            description: statusInfo.rejected
                ? "Final decision"
                : "Hazard confirmed",
        },
    ];
}

/*
 * Citizens will be notified about verified hazards
 * within this distance.
 *
 * This is intentionally separate from the
 * 10 km correlation radius used by Stage 7.
 */
/*
 * Calculate distance between two coordinates
 * using the Haversine formula.
 */
function calculateDistanceKm(
    latitude1: number,
    longitude1: number,
    latitude2: number,
    longitude2: number
): number {
    const earthRadiusKm = 6371;

    const latitudeDifference =
        ((latitude2 - latitude1) * Math.PI) / 180;

    const longitudeDifference =
        ((longitude2 - longitude1) * Math.PI) / 180;

    const a =
        Math.sin(latitudeDifference / 2) *
        Math.sin(latitudeDifference / 2) +
        Math.cos((latitude1 * Math.PI) / 180) *
        Math.cos((latitude2 * Math.PI) / 180) *
        Math.sin(longitudeDifference / 2) *
        Math.sin(longitudeDifference / 2);

    const c =
        2 *
        Math.atan2(
            Math.sqrt(a),
            Math.sqrt(1 - a)
        );

    return earthRadiusKm * c;
}

function formatHazardName(
    hazardType: string
): string {
    return hazardType
        .replace(/_/g, " ")
        .toLowerCase()
        .replace(/\b\w/g, (character) =>
            character.toUpperCase()
        );
}

function formatDistance(distanceKm: number): string {
    if (distanceKm < 1) {
        return "< 1 km away";
    }

    return `${distanceKm.toFixed(1)} km away`;
}

function getSeverityClass(
    severity: string
): string {
    return `citizen-severity citizen-severity-${severity.toLowerCase()}`;
}

export default function CitizenDashboard({
    user,
}: CitizenDashboardProps) {
    const [events, setEvents] =
        useState<HazardEvent[]>([]);

    const [location, setLocation] =
        useState<UserLocation | null>(null);

    const [locationLoading, setLocationLoading] =
        useState(true);

    const [alertRadiusKm, setAlertRadiusKm] =
        useState<number | null>(null);

    const [manualLatitude, setManualLatitude] =
        useState("");

    const [manualLongitude, setManualLongitude] =
        useState("");

    const [eventsLoading, setEventsLoading] =
        useState(true);

    const [error, setError] =
        useState<string | null>(null);

    const [locationError, setLocationError] =
        useState<string | null>(null);

    /*
     * Controls the Report a Hazard modal.
     */
    const [showReportForm, setShowReportForm] =
        useState(false);

    /*
     * ============================================================
     * CITIZEN REPORT HISTORY
     * ============================================================
     */

    const [myReports, setMyReports] =
        useState<CitizenReport[]>([]);

    const [reportsLoading, setReportsLoading] =
        useState(true);

    const [reportsError, setReportsError] =
        useState<string | null>(null);

    async function loadMyReports() {
        try {
            setReportsLoading(true);
            setReportsError(null);
            setMyReports(await getMyReports<CitizenReport>());
        } catch (err) {
            setReportsError(
                err instanceof Error
                    ? err.message
                    : "Unable to load your report history."
            );
            setMyReports([]);
        } finally {
            setReportsLoading(false);
        }
    }

    /*
     * ============================================================
     * LOAD VERIFIED HAZARDS
     * ============================================================
     */

    async function loadHazards() {
        try {
            setEventsLoading(true);
            setError(null);

            setEvents(await getNearbyHazardEvents());
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to load hazard alerts."
            );
        } finally {
            setEventsLoading(false);
        }
    }

    /*
     * ============================================================
     * GET USER LOCATION
     * ============================================================
     */

    function requestLocation() {
        setLocationLoading(true);
        setLocationError(null);

        if (!navigator.geolocation) {
            setLocationError(
                "Geolocation is not supported by this browser."
            );

            setLocationLoading(false);
            return;
        }

        navigator.geolocation.getCurrentPosition(
            async (position) => {
                const currentLocation = {
                    latitude:
                        position.coords.latitude,
                    longitude:
                        position.coords.longitude,
                    accuracy:
                        position.coords.accuracy,
                    source: "GPS" as const,
                };

                try {
                    const saved =
                        await saveMonitoringLocation(currentLocation);

                    setLocation({
                        ...currentLocation,
                        latitude: saved.latitude ?? currentLocation.latitude,
                        longitude: saved.longitude ?? currentLocation.longitude,
                    });
                    setAlertRadiusKm(saved.alert_radius_km);
                    setLocationError(null);
                    await loadHazards();
                } catch (err) {
                    setLocationError(
                        err instanceof Error
                            ? `Could not save your location: ${err.message}`
                            : "Could not save your monitoring location."
                    );
                } finally {
                    setLocationLoading(false);
                }
            },
            (geoError) => {
                let message =
                    "Unable to determine your location.";

                if (
                    geoError.code ===
                    geoError.PERMISSION_DENIED
                ) {
                    message =
                        "Location permission was denied. Allow location access to receive nearby hazard alerts.";
                } else if (
                    geoError.code ===
                    geoError.POSITION_UNAVAILABLE
                ) {
                    message =
                        "Your current location is unavailable.";
                } else if (
                    geoError.code ===
                    geoError.TIMEOUT
                ) {
                    message =
                        "Location request timed out. Please try again.";
                }
                setLocationError(message);
                setLocationLoading(false);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 30000,
            }
        );
    }

    async function loadMonitoringLocation() {
        try {
            const settings = await getMonitoringLocation();
            setAlertRadiusKm(settings.alert_radius_km);
            if (
                settings.latitude !== null &&
                settings.longitude !== null
            ) {
                setLocation({
                    latitude: settings.latitude,
                    longitude: settings.longitude,
                    source: settings.source ?? "MANUAL",
                });
                setManualLatitude(String(settings.latitude));
                setManualLongitude(String(settings.longitude));
            }
        } catch (err) {
            setLocationError(
                err instanceof Error
                    ? err.message
                    : "Unable to load your saved monitoring location."
            );
        } finally {
            setLocationLoading(false);
        }
    }

    async function saveManualLocation(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        const latitude = Number(manualLatitude);
        const longitude = Number(manualLongitude);
        if (
            !manualLatitude.trim() ||
            !manualLongitude.trim() ||
            !Number.isFinite(latitude) ||
            !Number.isFinite(longitude) ||
            latitude < -90 ||
            latitude > 90 ||
            longitude < -180 ||
            longitude > 180
        ) {
            setLocationError(
                "Enter a valid latitude (-90 to 90) and longitude (-180 to 180)."
            );
            return;
        }

        setLocationLoading(true);
        setLocationError(null);
        try {
            const settings = await saveMonitoringLocation({
                latitude,
                longitude,
                source: "MANUAL",
            });
            setLocation({
                latitude: settings.latitude ?? latitude,
                longitude: settings.longitude ?? longitude,
                source: "MANUAL",
            });
            setAlertRadiusKm(settings.alert_radius_km);
            await loadHazards();
        } catch (err) {
            setLocationError(
                err instanceof Error
                    ? err.message
                    : "Unable to save the selected location."
            );
        } finally {
            setLocationLoading(false);
        }
    }

    /*
     * ============================================================
     * INITIAL LOAD
     * ============================================================
     */

    useEffect(() => {
        loadHazards();
        loadMyReports();
        loadMonitoringLocation();
    }, []);

    /*
     * ============================================================
     * CALCULATE NEARBY HAZARDS
     * ============================================================
     */

    const nearbyHazards = useMemo(() => {
        if (!location) return [];

        return events
            .map((event) => {
                const distance = calculateDistanceKm(
                    location.latitude,
                    location.longitude,
                    event.latitude,
                    event.longitude
                );

                return { event, distance };
            })
            .filter(({ distance }) => distance <= (alertRadiusKm ?? 0))
            .sort((a, b) => a.distance - b.distance);
    }, [events, location, alertRadiusKm]);

    /*
     * ============================================================
     * LOGOUT
     * ============================================================
     */

    function handleLogout() {
        logout();

        window.location.reload();
    }

    /*
     * ============================================================
     * REPORT SUBMITTED
     * ============================================================
     */

    function handleReportSubmitted() {
        setShowReportForm(false);

        /*
         * Refresh verified hazards after submission.
         *
         * The new report normally goes through
         * AI verification and moderator review first,
         * so it may not immediately appear here.
         */
        loadHazards();
        loadMyReports();
    }

    /*
     * ============================================================
     * RENDER
     * ============================================================
     */

    return (
        <div className="citizen-dashboard">

            {/* ==================================================
                HEADER
                ================================================== */}

            <header className="citizen-header">

                <div className="citizen-brand">

                    <div className="citizen-brand-icon">
                        🌊
                    </div>

                    <div>
                        <h1>CoastalEye</h1>

                        <span>
                            Citizen Safety Dashboard
                        </span>
                    </div>

                </div>

                <div className="citizen-user">

                    <div className="citizen-user-info">
                        <strong>
                            {user.email}
                        </strong>

                        <span>
                            {user.role}
                        </span>
                    </div>

                    <div className="citizen-header-actions">

                        <button
                            type="button"
                            className="report-hazard-button"
                            onClick={() =>
                                setShowReportForm(true)
                            }
                        >
                            🚨 Report a Hazard
                        </button>

                        <button
                            className="citizen-logout"
                            onClick={handleLogout}
                        >
                            Logout
                        </button>

                    </div>

                </div>

            </header>

            {/* ==================================================
                MAIN CONTENT
                ================================================== */}

            <main className="citizen-main">

                {/* HERO */}

                <section className="citizen-hero">

                    <div>

                        <div className="citizen-eyebrow">
                            COASTAL SAFETY
                        </div>

                        <h2>
                            Nearby Hazard Alerts
                        </h2>

                        <p>
                            CoastalEye checks verified
                            coastal hazard events near
                            your current location.
                        </p>

                    </div>

                    <div className="citizen-status">

                        <span
                            className={`status-dot ${location
                                ? ""
                                : "status-dot-inactive"
                                }`}
                        ></span>

                        <span>
                            {location
                                ? "Safety monitoring active"
                                : "Set a location for alerts"}
                        </span>

                    </div>

                </section>

                {/* ==================================================
                    LOCATION CARD
                    ================================================== */}

                <section className="citizen-location-card">

                    <div className="location-icon">
                        📍
                    </div>

                    <div className="location-content">

                        <h3>
                            Your Location
                        </h3>

                        {locationLoading ? (
                            <p>
                                Loading saved monitoring location...
                            </p>
                        ) : location ? (
                            <>
                                <p className="location-success">
                                    {location.source === "GPS"
                                        ? "GPS monitoring location saved"
                                        : "Manual monitoring location saved"}
                                </p>

                                {location.accuracy !== undefined && (
                                    <small>
                                        GPS accuracy: approximately{" "}
                                        {Math.round(location.accuracy)} meters
                                    </small>
                                )}
                            </>
                        ) : (
                            <p className="location-warning">
                                {locationError ||
                                    "Set a monitoring location to receive nearby alerts."}
                            </p>
                        )}

                    </div>

                    <button
                        className="location-button"
                        onClick={requestLocation}
                        disabled={locationLoading}
                    >
                        {locationLoading
                            ? "Locating..."
                            : "Use Current Location"}
                    </button>

                </section>

                <form
                    className="manual-location-form"
                    onSubmit={saveManualLocation}
                >
                    <label>
                        Monitoring latitude
                        <input
                            type="number"
                            min="-90"
                            max="90"
                            step="any"
                            value={manualLatitude}
                            onChange={(event) =>
                                setManualLatitude(event.target.value)
                            }
                            placeholder="e.g. 19.0760"
                        />
                    </label>
                    <label>
                        Monitoring longitude
                        <input
                            type="number"
                            min="-180"
                            max="180"
                            step="any"
                            value={manualLongitude}
                            onChange={(event) =>
                                setManualLongitude(event.target.value)
                            }
                            placeholder="e.g. 72.8777"
                        />
                    </label>
                    <button
                        className="location-button"
                        type="submit"
                        disabled={locationLoading}
                    >
                        Save Monitoring Point
                    </button>
                    <p>
                        Your saved location is used for nearby alerts and risk
                        estimates. Weather refreshes use a fixed coastal
                        checkpoint, not your exact coordinates.
                    </p>
                </form>

                {/* ==================================================
                    ERROR
                    ================================================== */}

                {error && (
                    <div className="citizen-error">

                        <strong>
                            Unable to load alerts
                        </strong>

                        <span>
                            {error}
                        </span>

                        <button
                            onClick={loadHazards}
                        >
                            Try Again
                        </button>

                    </div>
                )}

                {/* ==================================================
                    ALERT SUMMARY
                    ================================================== */}

                <section className="citizen-summary-grid">

                    <div className="citizen-stat-card">

                        <span className="stat-icon">
                            🚨
                        </span>

                        <div>
                            <strong>
                                {nearbyHazards.length}
                            </strong>

                            <span>
                                Nearby Alerts
                            </span>
                        </div>

                    </div>

                    <div className="citizen-stat-card">

                        <span className="stat-icon">
                            ✓
                        </span>

                        <div>
                            <strong>
                                {events.length}
                            </strong>

                            <span>
                                Nearby Verified Hazards
                            </span>
                        </div>

                    </div>

                    <div className="citizen-stat-card">

                        <span className="stat-icon">
                            📡
                        </span>

                        <div>
                            <strong>
                                {alertRadiusKm === null
                                    ? "Loading"
                                    : `${alertRadiusKm} km`}
                            </strong>

                            <span>
                                Alert Radius
                            </span>
                        </div>

                    </div>

                </section>

                {location && (
                    <MultiHazardPredictionCard
                        latitude={location.latitude}
                        longitude={location.longitude}
                    />
                )}

                {/* ==================================================
                    LIVE HAZARD MAP
                    ================================================== */}

                <section className="citizen-alert-section">
                    <HazardMap
                        hazards={events}
                        reports={myReports}
                    />
                </section>

                {/* ==================================================
                    NEARBY ALERTS
                    ================================================== */}

                <section className="citizen-alert-section">

                    <div className="section-heading">

                        <div>
                            <h3>
                                Nearby Hazard Alerts
                            </h3>

                            <p>
                                Verified hazards within{" "}
                                {alertRadiusKm === null
                                    ? "the configured radius"
                                    : `${alertRadiusKm} km`}
                                of your location.
                            </p>
                        </div>

                        <button
                            className="refresh-button"
                            onClick={loadHazards}
                            disabled={eventsLoading}
                        >
                            {eventsLoading
                                ? "Refreshing..."
                                : "Refresh Alerts"}
                        </button>

                    </div>

                    {/* Location unavailable */}

                    {!location &&
                        !locationLoading && (
                            <div className="no-location-card">

                                <div>
                                    📍
                                </div>

                                <h4>
                                    Location Required
                                </h4>

                                <p>
                                    CoastalEye cannot
                                    determine which
                                    hazards are near you
                                    until you save a monitoring location. You can
                                    use GPS or enter coordinates manually.
                                </p>

                                <button
                                    onClick={
                                        requestLocation
                                    }
                                >
                                    Use Current Location
                                </button>

                            </div>
                        )}

                    {/* Loading */}

                    {location &&
                        eventsLoading && (
                            <div className="citizen-loading">
                                Loading verified
                                hazard alerts...
                            </div>
                        )}

                    {/* No nearby hazards */}

                    {location &&
                        !eventsLoading &&
                        nearbyHazards.length ===
                        0 && (
                            <div className="safe-card">

                                <div className="safe-icon">
                                    ✓
                                </div>

                                <h4>
                                    No Nearby Verified
                                    Hazards
                                </h4>

                                <p>
                                    No verified coastal
                                    hazard has been
                                    detected within{" "}
                                    {alertRadiusKm === null
                                        ? "the configured radius"
                                        : `${alertRadiusKm} km`}
                                    of your current
                                    location.
                                </p>

                                <span>
                                    Continue to stay
                                    alert and follow
                                    official safety
                                    instructions.
                                </span>

                            </div>
                        )}

                    {/* Nearby hazards */}

                    {location &&
                        !eventsLoading &&
                        nearbyHazards.length > 0 && (
                            <div className="hazard-alert-list">

                                {nearbyHazards.map(
                                    ({
                                        event,
                                        distance,
                                    }) => (
                                        <article
                                            className="hazard-alert-card"
                                            key={event.id}
                                        >

                                            <div className="alert-card-top">

                                                <div
                                                    className={getSeverityClass(
                                                        event.severity
                                                    )}
                                                >
                                                    {event.severity}
                                                </div>

                                                <span className="verified-badge">
                                                    ✓ VERIFIED
                                                </span>

                                            </div>

                                            <h4>
                                                {formatHazardName(
                                                    event.hazard_type
                                                )}
                                            </h4>

                                            <p className="alert-title">
                                                {event.title}
                                            </p>

                                            {event.description && (
                                                <p className="alert-description">
                                                    {
                                                        event.description
                                                    }
                                                </p>
                                            )}

                                            <div className="alert-details">

                                                <span>
                                                    📍{" "}
                                                    {event.location_name ||
                                                        "Coastal location"}
                                                </span>

                                                <span>
                                                    📏{" "}
                                                    {formatDistance(
                                                        distance
                                                    )}
                                                </span>

                                                <span>
                                                    🎯{" "}
                                                    {Math.round(
                                                        event.confidence_score *
                                                        100
                                                    )}
                                                    % confidence
                                                </span>

                                            </div>

                                            <div className="alert-footer">

                                                <span>
                                                    Evidence sources:{" "}
                                                    {
                                                        event.source_count
                                                    }
                                                </span>

                                                <span>
                                                    Event #
                                                    {event.id}
                                                </span>

                                            </div>

                                        </article>
                                    )
                                )}

                            </div>
                        )}

                </section>

                {/* ==================================================
                    MY REPORT HISTORY
                    ================================================== */}

                <section
                    className="citizen-alert-section"
                    style={{ marginTop: "24px" }}
                >
                    <div className="section-heading">
                        <div>
                            <h3>My Report History</h3>
                            <p>
                                Track every report you submit and see exactly
                                where it is in the CoastalEye verification process.
                            </p>
                        </div>

                        <button
                            className="refresh-button"
                            onClick={loadMyReports}
                            disabled={reportsLoading}
                        >
                            {reportsLoading
                                ? "Loading..."
                                : "Refresh History"}
                        </button>
                    </div>

                    {reportsError && (
                        <div className="citizen-error">
                            <strong>
                                Unable to load report history
                            </strong>

                            <span>{reportsError}</span>

                            <button
                                type="button"
                                onClick={loadMyReports}
                            >
                                Try Again
                            </button>
                        </div>
                    )}

                    {reportsLoading ? (
                        <div className="citizen-loading">
                            Loading your submitted reports...
                        </div>
                    ) : myReports.length === 0 ? (
                        <div className="safe-card">
                            <div className="safe-icon">📋</div>

                            <h4>No Reports Yet</h4>

                            <p>
                                You have not submitted any hazard reports yet.
                            </p>

                            <span>
                                Use the “Report a Hazard” button above to submit
                                your first report.
                            </span>
                        </div>
                    ) : (
                        <div
                            style={{
                                display: "grid",
                                gridTemplateColumns:
                                    "repeat(auto-fit, minmax(340px, 1fr))",
                                gap: "18px",
                            }}
                        >
                            {myReports.map((report) => {
                                const statusInfo = getReportStatusInfo(
                                    report.status
                                );
                                const timeline = getReportTimelineSteps(
                                    report.status
                                );

                                return (
                                    <article
                                        key={report.id}
                                        style={{
                                            background: "#ffffff",
                                            border: `1px solid ${statusInfo.tone}33`,
                                            borderRadius: "16px",
                                            padding: "18px",
                                            boxShadow:
                                                "0 8px 24px rgba(15, 23, 42, 0.06)",
                                        }}
                                    >
                                        <div
                                            style={{
                                                display: "flex",
                                                justifyContent: "space-between",
                                                alignItems: "flex-start",
                                                gap: "12px",
                                                marginBottom: "14px",
                                            }}
                                        >
                                            <div>
                                                <span
                                                    style={{
                                                        fontSize: "12px",
                                                        fontWeight: 700,
                                                        letterSpacing: "0.04em",
                                                        opacity: 0.65,
                                                    }}
                                                >
                                                    REPORT #{report.id}
                                                </span>

                                                <h4
                                                    style={{
                                                        margin: "5px 0 0",
                                                    }}
                                                >
                                                    {formatHazardName(
                                                        report.hazard_type
                                                    )}
                                                </h4>
                                            </div>

                                            <span
                                                className={getSeverityClass(
                                                    report.severity
                                                )}
                                            >
                                                {report.severity}
                                            </span>
                                        </div>

                                        {/* CURRENT STATUS */}
                                        <div
                                            style={{
                                                borderRadius: "14px",
                                                padding: "14px",
                                                background: `${statusInfo.tone}12`,
                                                border: `1px solid ${statusInfo.tone}30`,
                                                marginBottom: "16px",
                                            }}
                                        >
                                            <div
                                                style={{
                                                    display: "flex",
                                                    alignItems: "center",
                                                    gap: "8px",
                                                    fontWeight: 800,
                                                    color: statusInfo.tone,
                                                    fontSize: "15px",
                                                }}
                                            >
                                                <span>{statusInfo.icon}</span>
                                                <span>
                                                    Current Status: {statusInfo.label}
                                                </span>
                                            </div>

                                            <p
                                                style={{
                                                    margin: "7px 0 0",
                                                    fontSize: "13px",
                                                    lineHeight: 1.5,
                                                }}
                                            >
                                                {statusInfo.message}
                                            </p>
                                        </div>

                                        {/* STATUS TIMELINE */}
                                        <div
                                            style={{
                                                marginBottom: "16px",
                                                padding: "14px 8px 4px",
                                                borderRadius: "12px",
                                                background: "#f8fafc",
                                            }}
                                        >
                                            <strong
                                                style={{
                                                    display: "block",
                                                    fontSize: "13px",
                                                    marginBottom: "14px",
                                                    paddingLeft: "6px",
                                                }}
                                            >
                                                Report Progress
                                            </strong>

                                            <div
                                                style={{
                                                    display: "grid",
                                                    gridTemplateColumns: "repeat(4, 1fr)",
                                                    gap: "4px",
                                                }}
                                            >
                                                {timeline.map((step, index) => {
                                                    const completed =
                                                        index <= statusInfo.currentStep;
                                                    const current =
                                                        index === statusInfo.currentStep &&
                                                        !statusInfo.final;

                                                    return (
                                                        <div
                                                            key={step.label}
                                                            style={{
                                                                position: "relative",
                                                                textAlign: "center",
                                                                minWidth: 0,
                                                            }}
                                                        >
                                                            <div
                                                                style={{
                                                                    display: "flex",
                                                                    alignItems: "center",
                                                                    marginBottom: "8px",
                                                                }}
                                                            >
                                                                {index > 0 && (
                                                                    <div
                                                                        style={{
                                                                            height: "3px",
                                                                            flex: 1,
                                                                            background:
                                                                                completed
                                                                                    ? statusInfo.tone
                                                                                    : "#cbd5e1",
                                                                            borderRadius: "999px",
                                                                        }}
                                                                    />
                                                                )}

                                                                <div
                                                                    title={
                                                                        current
                                                                            ? "Current status"
                                                                            : completed
                                                                                ? "Completed"
                                                                                : "Not reached yet"
                                                                    }
                                                                    style={{
                                                                        width: "26px",
                                                                        height: "26px",
                                                                        flexShrink: 0,
                                                                        borderRadius: "50%",
                                                                        display: "flex",
                                                                        alignItems: "center",
                                                                        justifyContent: "center",
                                                                        margin: "0 auto",
                                                                        background: completed
                                                                            ? statusInfo.tone
                                                                            : "#e2e8f0",
                                                                        color: completed
                                                                            ? "#ffffff"
                                                                            : "#64748b",
                                                                        fontSize: "12px",
                                                                        fontWeight: 800,
                                                                        border: current
                                                                            ? `3px solid ${statusInfo.tone}55`
                                                                            : "none",
                                                                    }}
                                                                >
                                                                    {completed ? "✓" : index + 1}
                                                                </div>

                                                                {index < timeline.length - 1 && (
                                                                    <div
                                                                        style={{
                                                                            height: "3px",
                                                                            flex: 1,
                                                                            background:
                                                                                index < statusInfo.currentStep
                                                                                    ? statusInfo.tone
                                                                                    : "#cbd5e1",
                                                                            borderRadius: "999px",
                                                                        }}
                                                                    />
                                                                )}
                                                            </div>

                                                            <div
                                                                style={{
                                                                    fontSize: "11px",
                                                                    fontWeight: 800,
                                                                    lineHeight: 1.25,
                                                                    color: completed
                                                                        ? statusInfo.tone
                                                                        : "#64748b",
                                                                    padding: "0 2px",
                                                                }}
                                                            >
                                                                {step.label}
                                                            </div>

                                                            <div
                                                                style={{
                                                                    fontSize: "10px",
                                                                    color: "#64748b",
                                                                    lineHeight: 1.3,
                                                                    marginTop: "3px",
                                                                    padding: "0 2px",
                                                                }}
                                                            >
                                                                {step.description}
                                                            </div>
                                                        </div>
                                                    );
                                                })}
                                            </div>
                                        </div>

                                        {report.description && (
                                            <p
                                                style={{
                                                    margin: "0 0 12px",
                                                    lineHeight: 1.55,
                                                }}
                                            >
                                                {report.description}
                                            </p>
                                        )}

                                        <div
                                            style={{
                                                display: "grid",
                                                gap: "6px",
                                                fontSize: "13px",
                                                opacity: 0.85,
                                            }}
                                        >
                                            <span>
                                                📍 {
                                                    report.location_name ||
                                                    `${report.latitude.toFixed(4)}, ${report.longitude.toFixed(4)}`
                                                }
                                            </span>

                                            <span>
                                                🕒 {
                                                    new Date(
                                                        report.created_at
                                                    ).toLocaleString()
                                                }
                                            </span>

                                            {report.verification_result?.assessment_score != null && (
                                                    <span>
                                                        Evidence assessment: {
                                                            report.verification_result.assessment_score
                                                        }/100 (not a probability)
                                                    </span>
                                            )}

                                            {report.crowd_confidence_score !==
                                                null &&
                                                report.crowd_confidence_score !==
                                                undefined && (
                                                    <span>
                                                        👥 Crowd confidence: {
                                                            Math.round(
                                                                report.crowd_confidence_score *
                                                                100
                                                            )
                                                        }%
                                                    </span>
                                                )}

                                            <span>
                                                🎁 Coins rewarded: {
                                                    report.coins_rewarded ?? 0
                                                }
                                            </span>
                                        </div>

                                        {report.moderator_notes && (
                                            <div
                                                style={{
                                                    marginTop: "12px",
                                                    padding: "10px 12px",
                                                    borderRadius: "10px",
                                                    background: statusInfo.rejected
                                                        ? "#fef2f2"
                                                        : "#f8fafc",
                                                    border: statusInfo.rejected
                                                        ? "1px solid #fecaca"
                                                        : "1px solid #e2e8f0",
                                                    fontSize: "13px",
                                                }}
                                            >
                                                <strong>
                                                    Moderator notes:
                                                </strong>{" "}
                                                {report.moderator_notes}
                                            </div>
                                        )}

                                        {report.media &&
                                            report.media.length > 0 && (
                                                <div
                                                    style={{
                                                        marginTop: "14px",
                                                        display: "grid",
                                                        gap: "10px",
                                                    }}
                                                >
                                                    <strong
                                                        style={{
                                                            fontSize: "13px",
                                                        }}
                                                    >
                                                        📎 Evidence
                                                    </strong>

                                                    {report.media.map((media) => {
                                                        const mediaUrl =
                                                            getMediaUrl(
                                                                media.media_url
                                                            );
                                                        const isVideo =
                                                            media.media_type
                                                                .toLowerCase()
                                                                .startsWith(
                                                                    "video"
                                                                );

                                                        return (
                                                            <div
                                                                key={media.id}
                                                                style={{
                                                                    border:
                                                                        "1px solid rgba(15, 23, 42, 0.10)",
                                                                    borderRadius:
                                                                        "12px",
                                                                    overflow:
                                                                        "hidden",
                                                                    background:
                                                                        "#f8fafc",
                                                                }}
                                                            >
                                                                {isVideo ? (
                                                                    <video
                                                                        src={
                                                                            mediaUrl
                                                                        }
                                                                        controls
                                                                        preload="metadata"
                                                                        style={{
                                                                            display:
                                                                                "block",
                                                                            width:
                                                                                "100%",
                                                                            maxHeight:
                                                                                "280px",
                                                                            background:
                                                                                "#000",
                                                                        }}
                                                                    />
                                                                ) : (
                                                                    <a
                                                                        href={
                                                                            mediaUrl
                                                                        }
                                                                        target="_blank"
                                                                        rel="noopener noreferrer"
                                                                        style={{
                                                                            display:
                                                                                "block",
                                                                        }}
                                                                    >
                                                                        <img
                                                                            src={
                                                                                mediaUrl
                                                                            }
                                                                            alt={`Evidence for report #${report.id}`}
                                                                            style={{
                                                                                display:
                                                                                    "block",
                                                                                width:
                                                                                    "100%",
                                                                                maxHeight:
                                                                                    "280px",
                                                                                objectFit:
                                                                                    "cover",
                                                                            }}
                                                                        />
                                                                    </a>
                                                                )}

                                                                <div
                                                                    style={{
                                                                        padding:
                                                                            "8px 10px",
                                                                        fontSize:
                                                                            "12px",
                                                                        display:
                                                                            "flex",
                                                                        justifyContent:
                                                                            "space-between",
                                                                        gap:
                                                                            "8px",
                                                                    }}
                                                                >
                                                                    <span>
                                                                        {isVideo
                                                                            ? "Video evidence"
                                                                            : "Photo evidence"}
                                                                    </span>

                                                                    {media.is_duplicate && (
                                                                        <strong>
                                                                            Duplicate detected
                                                                        </strong>
                                                                    )}
                                                                </div>
                                                            </div>
                                                        );
                                                    })}
                                                </div>
                                            )}
                                    </article>
                                );
                            })}
                        </div>
                    )}
                </section>

                {/* ==================================================
                    SAFETY INFORMATION
                    ================================================== */}

                <section className="citizen-safety-info">

                    <div className="safety-info-icon">
                        🛡️
                    </div>

                    <div>

                        <h3>
                            Important Safety Notice
                        </h3>

                        <p>
                            CoastalEye alerts are generated
                            from verified hazard events.
                            Always follow instructions from
                            local authorities and emergency
                            services during an actual
                            emergency.
                        </p>

                    </div>

                </section>

            </main>

            {/* ==================================================
                FOOTER
                ================================================== */}

            <footer className="citizen-footer">
                CoastalEye • Coastal Hazard Early Warning
                System
            </footer>

            {/* ==================================================
                REPORT HAZARD MODAL
                ================================================== */}

            {showReportForm && (
                <ReportHazard
                    onClose={() =>
                        setShowReportForm(false)
                    }
                    onSubmitted={
                        handleReportSubmitted
                    }
                />
            )}

        </div>
    );
}