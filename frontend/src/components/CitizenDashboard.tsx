import { useEffect, useMemo, useState } from "react";
import {
    getHazardEvents,
    logout,
} from "../services/api";
import type { HazardEvent } from "../types/hazardEvent";
import "./CitizenDashboard.css";
import ReportHazard from "./ReportHazard";
import HazardMap from "./HazardMap";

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
    accuracy: number;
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
    created_at: string;
    updated_at: string | null;
    media: ReportMedia[];
}

const API_BASE_URL = "http://localhost:8000";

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
const ALERT_RADIUS_KM = 25;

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

function formatDistance(
    distanceKm: number
): string {
    if (distanceKm < 1) {
        return `${Math.round(distanceKm * 1000)} m away`;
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

            const token =
                localStorage.getItem(
                    "coastaleye_access_token"
                );

            if (!token) {
                throw new Error(
                    "Authentication required. Please log in again."
                );
            }

            const response = await fetch(
                `${API_BASE_URL}/api/v1/reports/my?skip=0&limit=100`,
                {
                    method: "GET",
                    headers: {
                        Authorization: `Bearer ${token}`,
                    },
                }
            );

            if (!response.ok) {
                let message =
                    `Failed to load report history (${response.status}).`;

                try {
                    const data =
                        await response.json();

                    if (
                        data &&
                        typeof data.detail === "string"
                    ) {
                        message = data.detail;
                    }
                } catch {
                    // Keep the default message.
                }

                throw new Error(message);
            }

            const data =
                await response.json();

            setMyReports(
                Array.isArray(data)
                    ? data
                    : []
            );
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

            const data =
                await getHazardEvents(50);

            /*
             * Citizens should only see hazards that
             * have been verified by moderators.
             */
            const verifiedEvents =
                data.filter(
                    (event) =>
                        event.status === "VERIFIED"
                );

            setEvents(verifiedEvents);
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
            (position) => {
                setLocation({
                    latitude:
                        position.coords.latitude,
                    longitude:
                        position.coords.longitude,
                    accuracy:
                        position.coords.accuracy,
                });

                setLocationError(null);
                setLocationLoading(false);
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

    /*
     * ============================================================
     * INITIAL LOAD
     * ============================================================
     */

    useEffect(() => {
        loadHazards();
        loadMyReports();
        requestLocation();
    }, []);

    /*
     * ============================================================
     * CALCULATE NEARBY HAZARDS
     * ============================================================
     */

    const nearbyHazards = useMemo(() => {
        if (!location) {
            return [];
        }

        return events
            .map((event) => {
                const distance =
                    calculateDistanceKm(
                        location.latitude,
                        location.longitude,
                        event.latitude,
                        event.longitude
                    );

                return {
                    event,
                    distance,
                };
            })
            .filter(
                ({ distance }) =>
                    distance <= ALERT_RADIUS_KM
            )
            .sort(
                (a, b) =>
                    a.distance - b.distance
            );
    }, [events, location]);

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

                        <span className="status-dot"></span>

                        <span>
                            Safety monitoring active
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
                                Detecting your
                                current location...
                            </p>
                        ) : location ? (
                            <>
                                <p className="location-success">
                                    Location detected
                                </p>

                                <small>
                                    Accuracy: approximately{" "}
                                    {Math.round(
                                        location.accuracy
                                    )}{" "}
                                    meters
                                </small>
                            </>
                        ) : (
                            <p className="location-warning">
                                {locationError}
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
                            : "Refresh Location"}
                    </button>

                </section>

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
                                Verified Hazards
                            </span>
                        </div>

                    </div>

                    <div className="citizen-stat-card">

                        <span className="stat-icon">
                            📡
                        </span>

                        <div>
                            <strong>
                                {ALERT_RADIUS_KM} km
                            </strong>

                            <span>
                                Alert Radius
                            </span>
                        </div>

                    </div>

                </section>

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
                                {ALERT_RADIUS_KM} km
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
                                    until location access
                                    is allowed.
                                </p>

                                <button
                                    onClick={
                                        requestLocation
                                    }
                                >
                                    Allow Location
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
                                    {ALERT_RADIUS_KM} km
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

                                            {report.ai_confidence_score !== null &&
                                                report.ai_confidence_score !==
                                                undefined && (
                                                    <span>
                                                        🤖 AI confidence: {
                                                            Math.round(
                                                                report.ai_confidence_score *
                                                                100
                                                            )
                                                        }%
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