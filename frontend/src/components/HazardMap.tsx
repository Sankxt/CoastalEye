import { useEffect, useMemo, useState } from "react";
import {
    CircleMarker,
    MapContainer,
    Marker,
    Popup,
    TileLayer,
    useMap,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

interface HazardEvent {
    id: number;
    hazard_type: string;
    severity: string;
    latitude: number;
    longitude: number;
    location_name?: string | null;
    confidence_score?: number;
    source_count?: number;
    title: string;
    description?: string | null;
    status: string;
    start_time?: string | null;
    last_updated?: string;
    created_at?: string;
}

interface CitizenReport {
    id: number;
    hazard_type: string;
    severity: string;
    description: string;
    latitude: number;
    longitude: number;
    location_name?: string | null;
    status: string;
    ai_confidence_score?: number | null;
    crowd_confidence_score?: number | null;
    created_at: string;
}

interface HazardMapProps {
    hazards: HazardEvent[];
    reports?: CitizenReport[];
}

interface UserLocation {
    latitude: number;
    longitude: number;
}

/* -------------------------------------------------------
   CONSTANTS
------------------------------------------------------- */

const DEFAULT_CENTER: [number, number] = [
    19.076,
    72.8777,
];

const DEFAULT_ZOOM = 7;

/* -------------------------------------------------------
   HELPERS
------------------------------------------------------- */

function getSeverityColor(severity: string): string {
    switch (severity.toUpperCase()) {
        case "HIGH":
            return "#dc2626";

        case "MEDIUM":
            return "#f97316";

        case "LOW":
            return "#eab308";

        default:
            return "#2563eb";
    }
}

function getSeverityEmoji(severity: string): string {
    switch (severity.toUpperCase()) {
        case "HIGH":
            return "🔴";

        case "MEDIUM":
            return "🟠";

        case "LOW":
            return "🟡";

        default:
            return "🔵";
    }
}

function formatText(value: string | null | undefined): string {
    if (!value) {
        return "N/A";
    }

    return value
        .replace(/_/g, " ")
        .toLowerCase()
        .replace(/\b\w/g, (character) =>
            character.toUpperCase()
        );
}

function formatDate(
    value: string | null | undefined
): string {
    if (!value) {
        return "N/A";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return date.toLocaleString("en-IN", {
        dateStyle: "medium",
        timeStyle: "short",
    });
}

/* -------------------------------------------------------
   HAZARD MARKER
------------------------------------------------------- */

function createHazardIcon(
    severity: string
) {
    const color = getSeverityColor(severity);

    return L.divIcon({
        className: "coastaleye-hazard-marker",

        html: `
            <div
                style="
                    width: 24px;
                    height: 24px;
                    background: ${color};
                    border: 3px solid white;
                    border-radius: 50%;
                    box-shadow:
                        0 2px 8px rgba(0, 0, 0, 0.35);
                "
            ></div>
        `,

        iconSize: [30, 30],
        iconAnchor: [15, 15],
        popupAnchor: [0, -15],
    });
}

/* -------------------------------------------------------
   CITIZEN REPORT MARKER
------------------------------------------------------- */

function createReportIcon() {
    return L.divIcon({
        className: "coastaleye-report-marker",

        html: `
            <div
                style="
                    width: 30px;
                    height: 30px;
                    background: white;
                    border: 3px solid #2563eb;
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 15px;
                    box-shadow:
                        0 2px 8px rgba(0, 0, 0, 0.35);
                "
            >
                📍
            </div>
        `,

        iconSize: [36, 36],
        iconAnchor: [18, 18],
        popupAnchor: [0, -18],
    });
}

/* -------------------------------------------------------
   USER LOCATION MARKER
------------------------------------------------------- */


/* -------------------------------------------------------
   MAP FLY COMPONENT
------------------------------------------------------- */

interface MapControllerProps {
    location: UserLocation | null;
    centerOnUser: boolean;
}

function MapController({
    location,
    centerOnUser,
}: MapControllerProps) {
    const map = useMap();

    useEffect(() => {
        if (
            centerOnUser &&
            location
        ) {
            map.flyTo(
                [
                    location.latitude,
                    location.longitude,
                ],
                12,
                {
                    duration: 1.2,
                }
            );
        }
    }, [
        centerOnUser,
        location,
        map,
    ]);

    return null;
}

/* -------------------------------------------------------
   HAZARD MAP
------------------------------------------------------- */

export default function HazardMap({
    hazards,
    reports = [],
}: HazardMapProps) {
    const [
        userLocation,
        setUserLocation,
    ] = useState<UserLocation | null>(
        null
    );

    const [
        locationLoading,
        setLocationLoading,
    ] = useState(false);

    const [
        locationError,
        setLocationError,
    ] = useState<string | null>(
        null
    );

    const [
        centerOnUser,
        setCenterOnUser,
    ] = useState(false);

    /* ---------------------------------------------------
       GET CURRENT LOCATION
    --------------------------------------------------- */

    function handleMyLocation() {
        if (!navigator.geolocation) {
            setLocationError(
                "Geolocation is not supported by this browser."
            );

            return;
        }

        setLocationLoading(true);
        setLocationError(null);

        navigator.geolocation.getCurrentPosition(
            (position) => {
                const location = {
                    latitude:
                        position.coords.latitude,

                    longitude:
                        position.coords.longitude,
                };

                setUserLocation(location);
                setCenterOnUser(
                    (previous) => !previous
                );
                setLocationLoading(false);
            },

            (error) => {
                setLocationLoading(false);

                switch (error.code) {
                    case error.PERMISSION_DENIED:
                        setLocationError(
                            "Location permission was denied."
                        );
                        break;

                    case error.POSITION_UNAVAILABLE:
                        setLocationError(
                            "Your location is currently unavailable."
                        );
                        break;

                    case error.TIMEOUT:
                        setLocationError(
                            "Location request timed out."
                        );
                        break;

                    default:
                        setLocationError(
                            "Unable to determine your location."
                        );
                }
            },

            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 60000,
            }
        );
    }

    /* ---------------------------------------------------
       ONLY SHOW USEFUL HAZARDS
    --------------------------------------------------- */

    const visibleHazards = useMemo(() => {
        return hazards.filter(
            (hazard) => {
                const status =
                    hazard.status.toUpperCase();

                return (
                    status === "VERIFIED" ||
                    status === "UNDER_REVIEW" ||
                    status === "DETECTED" ||
                    status === "NEEDS_HUMAN_REVIEW"
                );
            }
        );
    }, [hazards]);

    /* ---------------------------------------------------
       COUNTS
    --------------------------------------------------- */

    const highCount =
        visibleHazards.filter(
            (hazard) =>
                hazard.severity.toUpperCase() ===
                "HIGH"
        ).length;

    const mediumCount =
        visibleHazards.filter(
            (hazard) =>
                hazard.severity.toUpperCase() ===
                "MEDIUM"
        ).length;

    const lowCount =
        visibleHazards.filter(
            (hazard) =>
                hazard.severity.toUpperCase() ===
                "LOW"
        ).length;

    return (
        <div
            style={{
                width: "100%",
                marginBottom: "24px",
            }}
        >
            {/* ------------------------------------------------
                HEADER
            ------------------------------------------------ */}

            <div
                style={{
                    display: "flex",
                    justifyContent:
                        "space-between",
                    alignItems: "center",
                    gap: "16px",
                    marginBottom: "12px",
                    flexWrap: "wrap",
                }}
            >
                <div>
                    <h2
                        style={{
                            margin: 0,
                            fontSize: "24px",
                            fontWeight: 700,
                        }}
                    >
                        🌊 CoastalEye — Live
                        Hazard Map
                    </h2>

                    <p
                        style={{
                            margin:
                                "5px 0 0",
                            color: "#64748b",
                            fontSize: "14px",
                        }}
                    >
                        Monitor verified and
                        active coastal hazards.
                    </p>
                </div>

                <button
                    type="button"
                    onClick={
                        handleMyLocation
                    }
                    disabled={
                        locationLoading
                    }
                    style={{
                        border: "none",
                        borderRadius: "10px",
                        padding:
                            "10px 16px",
                        background:
                            "#2563eb",
                        color: "white",
                        cursor:
                            locationLoading
                                ? "wait"
                                : "pointer",
                        fontWeight: 600,
                    }}
                >
                    {locationLoading
                        ? "📍 Locating..."
                        : "📍 My Location"}
                </button>
            </div>

            {/* ------------------------------------------------
                LOCATION ERROR
            ------------------------------------------------ */}

            {locationError && (
                <div
                    style={{
                        marginBottom:
                            "10px",
                        padding: "10px 14px",
                        borderRadius:
                            "10px",
                        background:
                            "#fef2f2",
                        color: "#b91c1c",
                        fontSize: "14px",
                    }}
                >
                    {locationError}
                </div>
            )}

            {/* ------------------------------------------------
                MAP
            ------------------------------------------------ */}

            <div
                style={{
                    width: "100%",
                    height: "520px",
                    borderRadius: "18px",
                    overflow: "hidden",
                    border:
                        "1px solid #e2e8f0",
                    boxShadow:
                        "0 4px 16px rgba(0,0,0,0.08)",
                }}
            >
                <MapContainer
                    center={DEFAULT_CENTER}
                    zoom={DEFAULT_ZOOM}
                    scrollWheelZoom={true}
                    style={{
                        width: "100%",
                        height: "100%",
                    }}
                >
                    <TileLayer
                        attribution='&copy; OpenStreetMap contributors'
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />

                    <MapController
                        location={
                            userLocation
                        }
                        centerOnUser={
                            centerOnUser
                        }
                    />

                    {/* ----------------------------------------
                        HAZARD EVENTS
                    ---------------------------------------- */}

                    {visibleHazards.map(
                        (hazard) => (
                            <Marker
                                key={`hazard-${hazard.id}`}
                                position={[
                                    hazard.latitude,
                                    hazard.longitude,
                                ]}
                                icon={createHazardIcon(
                                    hazard.severity
                                )}
                            >
                                <Popup>
                                    <div
                                        style={{
                                            minWidth:
                                                "240px",
                                        }}
                                    >
                                        <div
                                            style={{
                                                fontSize:
                                                    "18px",
                                                fontWeight:
                                                    700,
                                                marginBottom:
                                                    "8px",
                                            }}
                                        >
                                            {
                                                getSeverityEmoji(
                                                    hazard.severity
                                                )
                                            }{" "}
                                            {
                                                hazard.title
                                            }
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Hazard:
                                            </strong>{" "}
                                            {formatText(
                                                hazard.hazard_type
                                            )}
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Severity:
                                            </strong>{" "}
                                            {formatText(
                                                hazard.severity
                                            )}
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Status:
                                            </strong>{" "}
                                            {formatText(
                                                hazard.status
                                            )}
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Location:
                                            </strong>{" "}
                                            {hazard.location_name ||
                                                `${hazard.latitude.toFixed(
                                                    4
                                                )}, ${hazard.longitude.toFixed(
                                                    4
                                                )}`}
                                        </div>

                                        {hazard.description && (
                                            <div
                                                style={{
                                                    marginTop:
                                                        "10px",
                                                }}
                                            >
                                                {
                                                    hazard.description
                                                }
                                            </div>
                                        )}

                                        {typeof hazard.confidence_score ===
                                            "number" && (
                                                <div
                                                    style={{
                                                        marginTop:
                                                            "8px",
                                                    }}
                                                >
                                                    <strong>
                                                        Confidence:
                                                    </strong>{" "}
                                                    {(
                                                        hazard.confidence_score *
                                                        100
                                                    ).toFixed(
                                                        1
                                                    )}
                                                    %
                                                </div>
                                            )}

                                        <div
                                            style={{
                                                marginTop:
                                                    "8px",
                                                color: "#64748b",
                                                fontSize:
                                                    "12px",
                                            }}
                                        >
                                            Updated:{" "}
                                            {formatDate(
                                                hazard.last_updated
                                            )}
                                        </div>
                                    </div>
                                </Popup>
                            </Marker>
                        )
                    )}

                    {/* ----------------------------------------
                        CITIZEN REPORTS
                    ---------------------------------------- */}

                    {reports.map(
                        (report) => (
                            <Marker
                                key={`report-${report.id}`}
                                position={[
                                    report.latitude,
                                    report.longitude,
                                ]}
                                icon={createReportIcon()}
                            >
                                <Popup>
                                    <div
                                        style={{
                                            minWidth:
                                                "240px",
                                        }}
                                    >
                                        <div
                                            style={{
                                                fontSize:
                                                    "18px",
                                                fontWeight:
                                                    700,
                                                marginBottom:
                                                    "8px",
                                            }}
                                        >
                                            📍 Your
                                            Report #
                                            {
                                                report.id
                                            }
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Hazard:
                                            </strong>{" "}
                                            {formatText(
                                                report.hazard_type
                                            )}
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Severity:
                                            </strong>{" "}
                                            {
                                                report.severity
                                            }
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "6px",
                                            }}
                                        >
                                            <strong>
                                                Status:
                                            </strong>{" "}
                                            {formatText(
                                                report.status
                                            )}
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "8px",
                                            }}
                                        >
                                            <strong>
                                                Location:
                                            </strong>{" "}
                                            {report.location_name ||
                                                `${report.latitude.toFixed(
                                                    4
                                                )}, ${report.longitude.toFixed(
                                                    4
                                                )}`}
                                        </div>

                                        <div
                                            style={{
                                                marginBottom:
                                                    "8px",
                                            }}
                                        >
                                            {
                                                report.description
                                            }
                                        </div>

                                        {typeof report.ai_confidence_score ===
                                            "number" && (
                                                <div
                                                    style={{
                                                        fontSize:
                                                            "13px",
                                                    }}
                                                >
                                                    AI Confidence:{" "}
                                                    {(
                                                        report.ai_confidence_score *
                                                        100
                                                    ).toFixed(
                                                        1
                                                    )}
                                                    %
                                                </div>
                                            )}

                                        {typeof report.crowd_confidence_score ===
                                            "number" && (
                                                <div
                                                    style={{
                                                        fontSize:
                                                            "13px",
                                                    }}
                                                >
                                                    Crowd
                                                    Confidence:{" "}
                                                    {(
                                                        report.crowd_confidence_score *
                                                        100
                                                    ).toFixed(
                                                        1
                                                    )}
                                                    %
                                                </div>
                                            )}

                                        <div
                                            style={{
                                                marginTop:
                                                    "8px",
                                                color: "#64748b",
                                                fontSize:
                                                    "12px",
                                            }}
                                        >
                                            Submitted:{" "}
                                            {formatDate(
                                                report.created_at
                                            )}
                                        </div>
                                    </div>
                                </Popup>
                            </Marker>
                        )
                    )}

                    {/* ----------------------------------------
                        USER LOCATION
                    ---------------------------------------- */}

                    {userLocation && (
                        <CircleMarker
                            center={[
                                userLocation.latitude,
                                userLocation.longitude,
                            ]}
                            radius={8}
                            pathOptions={{
                                color: "#ffffff",
                                fillColor:
                                    "#2563eb",
                                fillOpacity: 1,
                                weight: 3,
                            }}
                        >
                            <Popup>
                                <strong>
                                    📍 Your
                                    Current
                                    Location
                                </strong>

                                <div
                                    style={{
                                        marginTop:
                                            "6px",
                                        fontSize:
                                            "12px",
                                    }}
                                >
                                    Latitude:{" "}
                                    {userLocation.latitude.toFixed(
                                        6
                                    )}
                                    <br />
                                    Longitude:{" "}
                                    {userLocation.longitude.toFixed(
                                        6
                                    )}
                                </div>
                            </Popup>
                        </CircleMarker>
                    )}
                </MapContainer>
            </div>

            {/* ------------------------------------------------
                LEGEND
            ------------------------------------------------ */}

            <div
                style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent:
                        "center",
                    gap: "18px",
                    flexWrap: "wrap",
                    marginTop: "12px",
                    padding: "12px",
                    borderRadius: "12px",
                    background:
                        "#f8fafc",
                    border:
                        "1px solid #e2e8f0",
                }}
            >
                <span>
                    🔴 High{" "}
                    <strong>
                        ({highCount})
                    </strong>
                </span>

                <span>
                    🟠 Medium{" "}
                    <strong>
                        ({mediumCount})
                    </strong>
                </span>

                <span>
                    🟡 Low{" "}
                    <strong>
                        ({lowCount})
                    </strong>
                </span>

                <span>
                    📍 My Reports{" "}
                    <strong>
                        ({reports.length})
                    </strong>
                </span>
            </div>
        </div>
    );
}