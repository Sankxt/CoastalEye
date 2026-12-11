import {
    Fragment,
    useCallback,
    useEffect,
    useMemo,
    useRef,
    useState,
} from "react";
import {
    Circle,
    CircleMarker,
    MapContainer,
    Marker,
    Popup,
    TileLayer,
    useMap,
    useMapEvents,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type {
    MapAlert,
    MapCheckpoint,
    MapIncident,
    MapLayers,
    MapPrediction,
    MapReport,
    MapViewport,
    MapWeatherObservation,
} from "../services/api";
import "./HazardMap.css";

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
    mapLayers?: MapLayers | null;
    layerVisibility?: MapLayerVisibility;
    onViewportChange?: (viewport: MapViewport) => void;
    onSelectFeature?: (selection: MapSelection) => void;
    searchText?: string;
}

export interface MapLayerVisibility {
    reports: boolean;
    incidents: boolean;
    cyclone: boolean;
    coastalFlood: boolean;
    highWave: boolean;
    weather: boolean;
    alerts: boolean;
    checkpoints: boolean;
}

export type MapSelection =
    | { kind: "report"; data: MapReport }
    | { kind: "incident"; data: MapIncident }
    | { kind: "prediction"; data: MapPrediction }
    | { kind: "weather"; data: MapWeatherObservation }
    | { kind: "alert"; data: MapAlert }
    | { kind: "checkpoint"; data: MapCheckpoint };

type MapFeature = MapSelection & {
    latitude: number;
    longitude: number;
    label: string;
};

interface LayerMarkersProps {
    mapLayers: MapLayers;
    layerVisibility: MapLayerVisibility;
    searchText: string;
    onSelectFeature?: (selection: MapSelection) => void;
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

function getFeatureAppearance(feature: MapFeature): {
    color: string;
    marker: string;
} {
    switch (feature.kind) {
        case "report":
            if (
                feature.data.status === "AI_PROCESSING" ||
                feature.data.status === "NEEDS_HUMAN_REVIEW"
            ) {
                return { color: "#7e22ce", marker: "AI" };
            }
            return {
                color: feature.data.status === "VERIFIED" ? "#15803d" : "#c2410c",
                marker: "R",
            };
        case "incident":
            return {
                color: feature.data.status === "VERIFIED" ? "#b91c1c" : "#7c3aed",
                marker: "!",
            };
        case "prediction":
            return {
                color: "#6d28d9",
                marker: feature.data.hazard_type === "CYCLONE"
                    ? "C"
                    : feature.data.hazard_type === "COASTAL_FLOOD"
                        ? "F"
                        : "W",
            };
        case "weather":
            return { color: "#0369a1", marker: "W" };
        case "alert":
            return { color: "#7f1d1d", marker: "A" };
        case "checkpoint":
            return { color: "#334155", marker: "CP" };
    }
}

function createFeatureIcon(feature: MapFeature): L.DivIcon {
    const appearance = getFeatureAppearance(feature);
    return L.divIcon({
        className: "coastaleye-layer-marker",
        html: `<span style="background:${appearance.color}">${appearance.marker}</span>`,
        iconSize: [32, 32],
        iconAnchor: [16, 16],
        popupAnchor: [0, -16],
    });
}

function createClusterIcon(count: number): L.DivIcon {
    return L.divIcon({
        className: "coastaleye-map-cluster",
        html: `<span>${count}</span>`,
        iconSize: [38, 38],
        iconAnchor: [19, 19],
    });
}

function getFeatureLabel(selection: MapSelection): string {
    switch (selection.kind) {
        case "report":
            return `Report #${selection.data.id} · ${selection.data.hazard_type}`;
        case "incident":
            return selection.data.title;
        case "prediction":
            return `${selection.data.hazard_type} estimate`;
        case "weather":
            return selection.data.location_name || "Weather observation";
        case "alert":
            return selection.data.title;
        case "checkpoint":
            return selection.data.name;
    }
}

function MapViewportReporter({
    onViewportChange,
}: {
    onViewportChange: (viewport: MapViewport) => void;
}) {
    const map = useMap();
    const lastViewport = useRef<MapViewport | null>(null);
    const reportViewport = useCallback(() => {
        const bounds = map.getBounds();
        const viewport = {
            min_lat: Math.max(-90, bounds.getSouth()),
            max_lat: Math.min(90, bounds.getNorth()),
            min_lon: Math.max(-180, bounds.getWest()),
            max_lon: Math.min(180, bounds.getEast()),
        };
        const previous = lastViewport.current;
        if (
            previous &&
            previous.min_lat === viewport.min_lat &&
            previous.max_lat === viewport.max_lat &&
            previous.min_lon === viewport.min_lon &&
            previous.max_lon === viewport.max_lon
        ) {
            return;
        }
        lastViewport.current = viewport;
        onViewportChange(viewport);
    }, [map, onViewportChange]);

    useMapEvents({
        moveend: reportViewport,
        zoomend: reportViewport,
    });

    useEffect(() => {
        map.whenReady(reportViewport);
    }, [map, reportViewport]);

    return null;
}

function LayerMarkers({
    mapLayers,
    layerVisibility,
    searchText,
    onSelectFeature,
}: LayerMarkersProps) {
    const map = useMap();
    const [zoom, setZoom] = useState(map.getZoom());
    useMapEvents({
        zoomend: () => setZoom(map.getZoom()),
    });

    const features: MapFeature[] = [];
    if (layerVisibility.reports) {
        features.push(...mapLayers.reports.map((data) => ({
            kind: "report" as const,
            data,
            latitude: data.latitude,
            longitude: data.longitude,
            label: `Report #${data.id} ${data.report_number} ${data.title || ""} ${data.hazard_type} ${data.status} ${data.location_name || ""}`,
        })));
    }
    if (layerVisibility.incidents) {
        features.push(...mapLayers.incidents.map((data) => ({
            kind: "incident" as const,
            data,
            latitude: data.latitude,
            longitude: data.longitude,
            label: `${data.title} ${data.hazard_type} ${data.status} ${data.location_name || ""}`,
        })));
    }
    if (layerVisibility.cyclone) {
        features.push(...mapLayers.predictions
            .filter((data) => data.hazard_type === "CYCLONE")
            .map((data) => ({
                kind: "prediction" as const,
                data,
                latitude: data.latitude,
                longitude: data.longitude,
                label: `${data.hazard_type} ${data.location_name || ""}`,
            })));
    }
    if (layerVisibility.coastalFlood) {
        features.push(...mapLayers.predictions
            .filter((data) => data.hazard_type === "COASTAL_FLOOD")
            .map((data) => ({
                kind: "prediction" as const,
                data,
                latitude: data.latitude,
                longitude: data.longitude,
                label: `${data.hazard_type} ${data.location_name || ""}`,
            })));
    }
    if (layerVisibility.highWave) {
        features.push(...mapLayers.predictions
            .filter((data) => data.hazard_type === "HIGH_WAVE")
            .map((data) => ({
                kind: "prediction" as const,
                data,
                latitude: data.latitude,
                longitude: data.longitude,
                label: `${data.hazard_type} ${data.location_name || ""}`,
            })));
    }
    if (layerVisibility.weather) {
        features.push(...mapLayers.weather_observations.map((data) => ({
            kind: "weather" as const,
            data,
            latitude: data.latitude,
            longitude: data.longitude,
            label: `Weather ${data.location_name || ""}`,
        })));
    }
    if (layerVisibility.alerts) {
        features.push(...mapLayers.alerts.map((data) => ({
            kind: "alert" as const,
            data,
            latitude: data.center_latitude,
            longitude: data.center_longitude,
            label: `${data.title} ${data.hazard_type} ${data.target_region_name || ""}`,
        })));
    }
    if (layerVisibility.checkpoints) {
        features.push(...mapLayers.checkpoints.map((data) => ({
            kind: "checkpoint" as const,
            data,
            latitude: data.latitude,
            longitude: data.longitude,
            label: data.name,
        })));
    }

    const normalizedSearch = searchText.trim().toLocaleLowerCase();
    const visibleFeatures = normalizedSearch
        ? features.filter((feature) =>
            feature.label.toLocaleLowerCase().includes(normalizedSearch),
        )
        : features;
    const groups = new Map<string, MapFeature[]>();
    visibleFeatures.forEach((feature) => {
        const point = map.project(
            L.latLng(feature.latitude, feature.longitude),
            zoom,
        );
        const key = `${Math.floor(point.x / 52)}:${Math.floor(point.y / 52)}`;
        const group = groups.get(key) ?? [];
        group.push(feature);
        groups.set(key, group);
    });

    return (
        <>
            {layerVisibility.alerts && mapLayers.alerts.map((alert) => (
                <Circle
                    key={`alert-coverage-${alert.id}`}
                    center={[alert.center_latitude, alert.center_longitude]}
                    radius={alert.radius_km * 1000}
                    pathOptions={{
                        color: "#b91c1c",
                        fillColor: "#ef4444",
                        fillOpacity: 0.1,
                        weight: 2,
                    }}
                />
            ))}
            {[...groups.values()].map((group) => {
                if (group.length > 1) {
                    const center: [number, number] = [
                        group.reduce((sum, feature) => sum + feature.latitude, 0) / group.length,
                        group.reduce((sum, feature) => sum + feature.longitude, 0) / group.length,
                    ];
                    return (
                        <Marker
                            key={`cluster-${group.map((item) => `${item.kind}-${item.kind === "checkpoint" ? item.data.name : item.data.id}`).join("-")}`}
                            position={center}
                            icon={createClusterIcon(group.length)}
                            eventHandlers={{
                                click: () => map.setView(center, Math.min(zoom + 2, 15)),
                            }}
                        >
                            <Popup>
                                <strong>{group.length} map features</strong>
                                <ul>
                                    {group.slice(0, 8).map((feature, index) => (
                                        <li key={`${feature.kind}-${feature.label}-${index}`}>
                                            <button
                                                type="button"
                                                onClick={() => onSelectFeature?.(feature)}
                                            >
                                                {feature.label}
                                            </button>
                                        </li>
                                    ))}
                                </ul>
                                {group.length > 8 && (
                                    <p>Zoom in to inspect the remaining features.</p>
                                )}
                            </Popup>
                        </Marker>
                    );
                }

                const feature = group[0];
                const position: [number, number] = [
                    feature.latitude,
                    feature.longitude,
                ];
                const featureKey = `${feature.kind}-${feature.kind === "checkpoint" ? feature.data.name : feature.data.id}`;
                return (
                    <Fragment key={featureKey}>
                        <Marker
                            position={position}
                            icon={createFeatureIcon(feature)}
                            eventHandlers={{
                                click: () => onSelectFeature?.(feature),
                            }}
                        >
                            <Popup>
                                <strong>{getFeatureLabel(feature)}</strong>
                                <div>{feature.kind === "report"
                                    ? `${feature.data.hazard_type} · ${feature.data.status}`
                                    : feature.kind === "incident"
                                        ? `${feature.data.hazard_type} · ${feature.data.status}`
                                        : feature.kind === "prediction"
                                            ? `${feature.data.risk_level} estimate`
                                            : feature.kind === "alert"
                                                ? `${feature.data.severity} active alert`
                                                : feature.kind === "weather"
                                                    ? feature.data.source
                                                    : feature.data.source}</div>
                                <small>Select marker to open details.</small>
                            </Popup>
                        </Marker>
                    </Fragment>
                );
            })}
        </>
    );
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
    mapLayers = null,
    layerVisibility,
    onViewportChange,
    onSelectFeature,
    searchText = "",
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
                        CoastalEye Coastal Intelligence Map
                    </h2>

                    <p
                        style={{
                            margin:
                                "5px 0 0",
                            color: "#64748b",
                            fontSize: "14px",
                        }}
                    >
                        Map symbols distinguish reports, verified incidents, model estimates,
                        stored observations, and active authorized alerts.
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

                    {onViewportChange && (
                        <MapViewportReporter
                            onViewportChange={onViewportChange}
                        />
                    )}

                    {mapLayers && layerVisibility && (
                        <LayerMarkers
                            mapLayers={mapLayers}
                            layerVisibility={layerVisibility}
                            searchText={searchText}
                            onSelectFeature={onSelectFeature}
                        />
                    )}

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
                {mapLayers ? (
                    <>
                        <span>🔴 Verified incident</span>
                        <span>🟢 Human-verified citizen report</span>
                        <span>🟠 Citizen report awaiting verification</span>
                        <span>🟣 Correlated incident under review</span>
                        <span>🟣 AI-flagged report / model estimate</span>
                        <span>🟤 Active authorized alert</span>
                        <span>🔵 Stored weather observation</span>
                        <span>⚫ Configured checkpoint</span>
                        <span>Numbered marker = clustered features; zoom in</span>
                    </>
                ) : (
                    <>
                        <span>
                            🔴 High{" "}
                            <strong>({highCount})</strong>
                        </span>
                        <span>
                            🟠 Medium{" "}
                            <strong>({mediumCount})</strong>
                        </span>
                        <span>
                            🟡 Low{" "}
                            <strong>({lowCount})</strong>
                        </span>
                        <span>
                            📍 My Reports{" "}
                            <strong>({reports.length})</strong>
                        </span>
                    </>
                )}
            </div>
        </div>
    );
}