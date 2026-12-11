import { useCallback, useEffect, useRef, useState } from "react";
import {
    getMapAnalytics,
    getMapLayers,
    type MapAnalytics,
    type MapFilters,
    type MapLayers,
    type MapViewport,
} from "../services/api";
import HazardMap, { type MapLayerVisibility, type MapSelection } from "./HazardMap";
import CoastalMapAnalytics from "./CoastalMapAnalytics";
import "./CoastalMapDashboard.css";

interface CoastalMapDashboardProps {
    userRole: string;
    onBack?: () => void;
    onOpenReportReview?: () => void;
}

interface FilterState {
    hazardType: string;
    status: string;
    severity: string;
    startDate: string;
    endDate: string;
    locationName: string;
    search: string;
}

const INITIAL_FILTERS: FilterState = {
    hazardType: "",
    status: "",
    severity: "",
    startDate: "",
    endDate: "",
    locationName: "",
    search: "",
};

const INITIAL_LAYERS: MapLayerVisibility = {
    reports: true,
    incidents: true,
    cyclone: true,
    coastalFlood: true,
    highWave: true,
    weather: false,
    alerts: true,
    checkpoints: false,
};

function toApiFilters(filters: FilterState): MapFilters {
    const result: MapFilters = { limit: 50 };
    if (filters.hazardType) result.hazard_type = filters.hazardType;
    if (filters.status) result.status = filters.status;
    if (filters.severity) result.severity = filters.severity;
    if (filters.locationName.trim()) {
        result.location_name = filters.locationName.trim();
    }
    if (filters.startDate) {
        result.start_date = `${filters.startDate}T00:00:00Z`;
    }
    if (filters.endDate) {
        result.end_date = `${filters.endDate}T23:59:59Z`;
    }
    return result;
}

export default function CoastalMapDashboard({
    userRole,
    onBack,
    onOpenReportReview,
}: CoastalMapDashboardProps) {
    const [viewport, setViewport] = useState<MapViewport | null>(null);
    const [filters, setFilters] = useState(INITIAL_FILTERS);
    const [layers, setLayers] = useState(INITIAL_LAYERS);
    const [mapData, setMapData] = useState<MapLayers | null>(null);
    const [analytics, setAnalytics] = useState<MapAnalytics | null>(null);
    const [selection, setSelection] = useState<MapSelection | null>(null);
    const [loading, setLoading] = useState(false);
    const [analyticsLoading, setAnalyticsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [analyticsError, setAnalyticsError] = useState<string | null>(null);
    const [lastUpdated, setLastUpdated] = useState<string | null>(null);
    const [refreshSequence, setRefreshSequence] = useState(0);
    const viewportRef = useRef<MapViewport | null>(null);
    const filtersRef = useRef<MapFilters>(toApiFilters(INITIAL_FILTERS));
    const inFlightRef = useRef(false);
    const queuedRef = useRef(false);

    const requestRefresh = useCallback(() => {
        setAnalyticsLoading(true);
        setAnalyticsError(null);
        setRefreshSequence((sequence) => sequence + 1);
    }, []);

    useEffect(() => {
        filtersRef.current = toApiFilters(filters);
    }, [filters]);

    const refreshMapData = useCallback(async () => {
        const currentViewport = viewportRef.current;
        if (!currentViewport) return;
        if (inFlightRef.current) {
            queuedRef.current = true;
            return;
        }

        inFlightRef.current = true;
        setLoading(true);
        setError(null);
        try {
            const result = await getMapLayers(
                currentViewport,
                filtersRef.current,
            );
            setMapData(result);
            setLastUpdated(result.generated_at);
        } catch (requestError) {
            setError(
                requestError instanceof Error
                    ? requestError.message
                    : "Unable to load map information.",
            );
        } finally {
            inFlightRef.current = false;
            setLoading(false);
            if (queuedRef.current) {
                queuedRef.current = false;
                requestRefresh();
            }
        }
    }, [requestRefresh]);

    const handleViewportChange = useCallback((nextViewport: MapViewport) => {
        viewportRef.current = nextViewport;
        setAnalyticsLoading(true);
        setAnalyticsError(null);
        setViewport(nextViewport);
    }, []);

    useEffect(() => {
        if (!viewport) return undefined;
        const timer = window.setTimeout(() => {
            void refreshMapData();
        }, 350);
        return () => window.clearTimeout(timer);
    }, [
        filters.endDate,
        filters.hazardType,
        filters.locationName,
        filters.severity,
        filters.startDate,
        filters.status,
        refreshSequence,
        refreshMapData,
        viewport,
    ]);

    useEffect(() => {
        if (!viewport) return undefined;
        let isCurrentRequest = true;
        const timer = window.setTimeout(() => {
            void getMapAnalytics(viewport)
                .then((result) => {
                    if (isCurrentRequest) setAnalytics(result);
                })
                .catch((requestError: unknown) => {
                    if (isCurrentRequest) {
                        setAnalyticsError(
                            requestError instanceof Error
                                ? requestError.message
                                : "Unable to load area analytics.",
                        );
                    }
                })
                .finally(() => {
                    if (isCurrentRequest) setAnalyticsLoading(false);
                });
        }, 350);
        return () => {
            isCurrentRequest = false;
            window.clearTimeout(timer);
        };
    }, [refreshSequence, viewport]);

    useEffect(() => {
        const timer = window.setInterval(requestRefresh, 5 * 60 * 1000);
        return () => window.clearInterval(timer);
    }, [requestRefresh]);

    const searchTerm = filters.search.trim().toLocaleLowerCase();
    const matchesSearch = (...values: Array<string | number | null>) =>
        !searchTerm || values.some((value) =>
            value !== null &&
            String(value).toLocaleLowerCase().includes(searchTerm),
        );
    const visibleCounts = mapData
        ? (layers.reports
            ? mapData.reports.filter((item) => matchesSearch(
                item.id,
                item.report_number,
                item.title,
                item.hazard_type,
                item.status,
                item.location_name,
            )).length
            : 0)
            + (layers.incidents
                ? mapData.incidents.filter((item) => matchesSearch(
                    item.title,
                    item.hazard_type,
                    item.status,
                    item.location_name,
                )).length
                : 0)
            + mapData.predictions.filter((item) =>
                (item.hazard_type === "CYCLONE" && layers.cyclone) ||
                (item.hazard_type === "COASTAL_FLOOD" && layers.coastalFlood) ||
                (item.hazard_type === "HIGH_WAVE" && layers.highWave),
            ).filter((item) => matchesSearch(
                item.hazard_type,
                item.location_name,
            )).length
            + (layers.weather
                ? mapData.weather_observations.filter((item) =>
                    matchesSearch(item.location_name),
                ).length
                : 0)
            + (layers.alerts
                ? mapData.alerts.filter((item) =>
                    matchesSearch(item.title, item.hazard_type, item.target_region_name),
                ).length
                : 0)
            + (layers.checkpoints
                ? mapData.checkpoints.filter((item) =>
                    matchesSearch(item.name),
                ).length
                : 0)
        : 0;

    function updateFilter<K extends keyof FilterState>(
        key: K,
        value: FilterState[K],
    ) {
        setFilters((current) => ({ ...current, [key]: value }));
    }

    return (
        <main className="coastal-map-workspace">
            <header className="coastal-map-header">
                <div>
                    <p className="coastal-map-eyebrow">COASTAL INTELLIGENCE</p>
                    <h1>Coastal monitoring map</h1>
                    <p>
                        Reports, verified incidents, stored observations,
                        active authorized alerts, and model estimates.
                    </p>
                </div>
                <div className="coastal-map-header-actions">
                    {onBack && (
                        <button type="button" onClick={onBack}>
                            Back to dashboard
                        </button>
                    )}
                    <button
                        type="button"
                        onClick={requestRefresh}
                        disabled={loading}
                    >
                        {loading ? "Updating…" : "Refresh map"}
                    </button>
                </div>
            </header>

            <section className="coastal-map-tools" aria-label="Map controls">
                <div className="coastal-map-filter-grid">
                    <label>
                        Hazard type
                        <select
                            value={filters.hazardType}
                            onChange={(event) =>
                                updateFilter("hazardType", event.target.value)
                            }
                        >
                            <option value="">All hazards</option>
                            <option value="CYCLONE">Cyclone</option>
                            <option value="COASTAL_FLOOD">Coastal flood</option>
                            <option value="HIGH_WAVE">High waves</option>
                            <option value="STORM_SURGE">Storm surge</option>
                            <option value="COASTAL_EROSION">Coastal erosion</option>
                            <option value="OTHER">Other</option>
                        </select>
                    </label>
                    <label>
                        Verification status
                        <select
                            value={filters.status}
                            onChange={(event) =>
                                updateFilter("status", event.target.value)
                            }
                        >
                            <option value="">All statuses</option>
                            <option value="SUBMITTED">Submitted</option>
                            <option value="PENDING">Pending</option>
                            <option value="UNDER_REVIEW">Under review</option>
                            <option value="NEEDS_HUMAN_REVIEW">Needs human review</option>
                            <option value="VERIFIED">Verified</option>
                            <option value="REJECTED">Rejected</option>
                        </select>
                    </label>
                    <label>
                        Severity
                        <select
                            value={filters.severity}
                            onChange={(event) =>
                                updateFilter("severity", event.target.value)
                            }
                        >
                            <option value="">All severity levels</option>
                            <option value="LOW">Low</option>
                            <option value="MEDIUM">Medium</option>
                            <option value="HIGH">High</option>
                            <option value="EXTREME">Extreme</option>
                        </select>
                    </label>
                    <label>
                        From date
                        <input
                            type="date"
                            value={filters.startDate}
                            max={filters.endDate || undefined}
                            onChange={(event) =>
                                updateFilter("startDate", event.target.value)
                            }
                        />
                    </label>
                    <label>
                        To date
                        <input
                            type="date"
                            value={filters.endDate}
                            min={filters.startDate || undefined}
                            onChange={(event) =>
                                updateFilter("endDate", event.target.value)
                            }
                        />
                    </label>
                    <label>
                        Coastal location
                        <input
                            type="search"
                            value={filters.locationName}
                            maxLength={100}
                            placeholder="Search known place names"
                            onChange={(event) =>
                                updateFilter("locationName", event.target.value)
                            }
                        />
                    </label>
                    <label>
                        Search loaded markers
                        <input
                            type="search"
                            value={filters.search}
                            placeholder="Location, title, or report ID"
                            onChange={(event) =>
                                updateFilter("search", event.target.value)
                            }
                        />
                    </label>
                </div>

                <fieldset className="coastal-map-layer-list">
                    <legend>Map layers</legend>
                    {([
                        ["reports", "Citizen reports"],
                        ["incidents", "Correlated incidents"],
                        ["cyclone", "Cyclone estimates"],
                        ["coastalFlood", "Coastal-flood estimates"],
                        ["highWave", "High-wave estimates"],
                        ["weather", "Weather observations"],
                        ["alerts", "Active authorized alerts"],
                        ["checkpoints", "Configured checkpoints"],
                    ] as const).map(([key, label]) => (
                        <label key={key} className="coastal-map-layer-option">
                            <input
                                type="checkbox"
                                checked={layers[key]}
                                onChange={(event) =>
                                    setLayers((current) => ({
                                        ...current,
                                        [key]: event.target.checked,
                                    }))
                                }
                            />
                            {label}
                        </label>
                    ))}
                </fieldset>
            </section>

            {error && (
                <div className="coastal-map-error" role="alert">
                    <span>{error}</span>
                    <button
                        type="button"
                        onClick={requestRefresh}
                    >
                        Retry
                    </button>
                </div>
            )}

            <div className="coastal-map-status" aria-live="polite">
                <span>{loading ? "Loading visible map area…" : `${visibleCounts} records in enabled layers`}</span>
                <span>
                    Last updated:{" "}
                    {lastUpdated
                        ? new Date(lastUpdated).toLocaleString()
                        : "Not yet loaded"}
                </span>
                <span>Refreshes every 5 minutes while this map is open.</span>
            </div>

            <div className="coastal-map-content">
                <section className="coastal-map-map-panel" aria-label="Interactive coastal map">
                    <HazardMap
                        hazards={[]}
                        reports={[]}
                        mapLayers={mapData}
                        layerVisibility={layers}
                        onViewportChange={handleViewportChange}
                        onSelectFeature={setSelection}
                        searchText={filters.search}
                    />
                    {loading && (
                        <div className="coastal-map-loading" role="status">
                            Updating map data…
                        </div>
                    )}
                    {!loading && mapData && visibleCounts === 0 && (
                        <p className="coastal-map-empty">
                            No map features match this viewport and filter selection.
                        </p>
                    )}
                </section>

                <aside className="coastal-map-detail" aria-label="Map analytics and feature details">
                    {selection ? (
                        <>
                            <div className="coastal-map-selected-heading">
                                <span>Selected feature</span>
                                <button
                                    type="button"
                                    onClick={() => setSelection(null)}
                                    aria-label="Close details and return to analytics"
                                >
                                    Back to analytics
                                </button>
                            </div>
                            <MapFeatureDetails
                                selection={selection}
                                userRole={userRole}
                                onReviewReport={onOpenReportReview}
                            />
                        </>
                    ) : (
                        <CoastalMapAnalytics
                            data={analytics}
                            loading={analyticsLoading}
                            error={analyticsError}
                            onRetry={requestRefresh}
                        />
                    )}
                </aside>
            </div>
        </main>
    );
}

function MapFeatureDetails({
    selection,
    userRole,
    onReviewReport,
}: {
    selection: MapSelection;
    userRole: string;
    onReviewReport?: () => void;
}) {
    const isPrivileged = [
        "MODERATOR",
        "AUTHORITY",
        "ADMIN",
        "SUPER_ADMIN",
    ].includes(userRole);

    if (selection.kind === "report") {
        const report = selection.data;
        return (
            <div>
                <p className="coastal-map-detail-kind">Citizen report</p>
                <h2>{report.title || `Report #${report.id}`}</h2>
                <dl>
                    <dt>Hazard</dt><dd>{report.hazard_type.replaceAll("_", " ")}</dd>
                    <dt>Severity</dt><dd>{report.severity}</dd>
                    <dt>Status</dt><dd>{report.status.replaceAll("_", " ")}</dd>
                    <dt>Location</dt><dd>{report.location_name || "Location recorded"}</dd>
                    <dt>Submitted</dt><dd>{new Date(report.created_at).toLocaleString()}</dd>
                    {report.can_view_details && report.ai_confidence_score !== null && (
                        <>
                            <dt>AI verification score</dt>
                            <dd>{(report.ai_confidence_score * 100).toFixed(1)}% (heuristic)</dd>
                        </>
                    )}
                </dl>
                {report.can_view_details && report.description && (
                    <p className="coastal-map-user-content">{report.description}</p>
                )}
                {isPrivileged && onReviewReport && (
                    <button type="button" onClick={onReviewReport}>
                        Open report review workflow
                    </button>
                )}
            </div>
        );
    }

    if (selection.kind === "incident") {
        const incident = selection.data;
        return (
            <div>
                <p className="coastal-map-detail-kind">Correlated incident</p>
                <h2>{incident.title}</h2>
                <dl>
                    <dt>Hazard</dt><dd>{incident.hazard_type.replaceAll("_", " ")}</dd>
                    <dt>Severity</dt><dd>{incident.severity}</dd>
                    <dt>Verification</dt><dd>{incident.status.replaceAll("_", " ")}</dd>
                    <dt>Evidence sources</dt><dd>{incident.source_count}</dd>
                    <dt>Updated</dt><dd>{new Date(incident.last_updated).toLocaleString()}</dd>
                </dl>
                {incident.description && (
                    <p className="coastal-map-user-content">{incident.description}</p>
                )}
            </div>
        );
    }

    if (selection.kind === "prediction") {
        const prediction = selection.data;
        return (
            <div>
                <p className="coastal-map-detail-kind">Model estimate · not a confirmed incident</p>
                <h2>{prediction.hazard_type.replaceAll("_", " ")}</h2>
                <dl>
                    <dt>Estimated risk</dt><dd>{prediction.risk_level}</dd>
                    <dt>Model score</dt><dd>{(prediction.probability * 100).toFixed(1)}% (not calibrated)</dd>
                    <dt>Composite estimate</dt>
                    <dd>
                        {prediction.composite_risk_score !== null
                            ? `${prediction.overall_risk_level || "Unavailable"} · ${prediction.composite_risk_score}/100`
                            : "Unavailable for this stored assessment"}
                    </dd>
                    <dt>Model</dt><dd>{prediction.model_name} {prediction.model_version}</dd>
                    <dt>Assessed</dt><dd>{new Date(prediction.timestamp).toLocaleString()}</dd>
                    <dt>Data source</dt><dd>{prediction.data_source || "Not recorded"}</dd>
                    <dt>Weather observation</dt>
                    <dd>{prediction.weather_observation_timestamp || "Unavailable"}</dd>
                    <dt>Ocean observation</dt>
                    <dd>{prediction.ocean_observation_timestamp || "Unavailable"}</dd>
                </dl>
                {prediction.used_fallback_inputs.length > 0 && (
                    <p>Fallback assumptions: {prediction.used_fallback_inputs.join(", ")}</p>
                )}
                <p className="coastal-map-disclaimer">
                    This stored model estimate is not a calibrated forecast or official warning.
                    The repository’s default training datasets contain generated samples.
                </p>
            </div>
        );
    }

    if (selection.kind === "weather") {
        const observation = selection.data;
        return (
            <div>
                <p className="coastal-map-detail-kind">Stored weather observation</p>
                <h2>{observation.location_name || "Observation location"}</h2>
                <dl>
                    <dt>Observed</dt><dd>{new Date(observation.timestamp).toLocaleString()}</dd>
                    <dt>Source</dt><dd>{observation.source}</dd>
                    <dt>Wind speed</dt><dd>{observation.wind_speed === null ? "Unavailable" : `${observation.wind_speed} km/h`}</dd>
                    <dt>Pressure</dt><dd>{observation.pressure === null ? "Unavailable" : `${observation.pressure} hPa`}</dd>
                    <dt>Wave height</dt><dd>{observation.wave_height === null ? "Unavailable" : `${observation.wave_height} m`}</dd>
                    <dt>Rainfall</dt><dd>{observation.rainfall === null ? "Unavailable" : `${observation.rainfall} mm`}</dd>
                </dl>
            </div>
        );
    }

    if (selection.kind === "alert") {
        const alert = selection.data;
        return (
            <div>
                <p className="coastal-map-detail-kind">Active authorized emergency alert</p>
                <h2>{alert.title}</h2>
                <dl>
                    <dt>Hazard</dt><dd>{alert.hazard_type.replaceAll("_", " ")}</dd>
                    <dt>Severity</dt><dd>{alert.severity}</dd>
                    <dt>Issuer role</dt><dd>{alert.issuer_role.replaceAll("_", " ")}</dd>
                    <dt>Issued</dt><dd>{new Date(alert.created_at).toLocaleString()}</dd>
                    <dt>Expires</dt><dd>{alert.expires_at ? new Date(alert.expires_at).toLocaleString() : "No expiry recorded"}</dd>
                    <dt>Coverage</dt><dd>{alert.target_region_name || `${alert.radius_km} km radius`}</dd>
                </dl>
                <p className="coastal-map-user-content">{alert.description}</p>
            </div>
        );
    }

    const checkpoint = selection.data;
    return (
        <div>
            <p className="coastal-map-detail-kind">Configured monitoring checkpoint</p>
            <h2>{checkpoint.name}</h2>
            <p>{checkpoint.source}. This location is not a coastal boundary.</p>
        </div>
    );
}
