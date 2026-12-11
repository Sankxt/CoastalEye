import type {
    EventSource,
    HazardEvent,
    HazardEventDetail,
} from "../types/hazardEvent";

export interface StoredUser {
    user_id: number;
    email: string;
    role: string;
}

interface LoginResponse extends StoredUser {
    access_token: string;
    refresh_token: string;
    token_type: string;
}

export interface RegistrationRequest {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
}

export interface MonitoringSettings {
    latitude: number | null;
    longitude: number | null;
    source: "GPS" | "MANUAL" | null;
    updated_at: string | null;
    alert_radius_km: number;
}

export interface MonitoringLocationInput {
    latitude: number;
    longitude: number;
    source: "GPS" | "MANUAL";
}

export type AdminAssignableRole =
    | "SUPER_ADMIN"
    | "ADMIN"
    | "MODERATOR"
    | "AUTHORITY"
    | "CITIZEN";

export interface AdminUser {
    id: number;
    uuid: string;
    email: string;
    full_name: string | null;
    role: string;
    is_active: boolean;
    phone_number: string | null;
    trust_score: number;
    coins: number;
    total_reports: number;
    verified_reports: number;
    created_at: string;
    updated_at: string;
}

export interface OperationalAlert {
    id: number;
    title: string;
    description: string;
    hazard_type: string;
    severity: string;
    center_latitude: number;
    center_longitude: number;
    radius_km: number;
    target_region_name: string | null;
    is_active: boolean;
    created_at: string;
    expires_at: string | null;
}

export interface AdminAuditLog {
    id: number;
    actor_user_id: number | null;
    action: string;
    target_entity: string;
    entity_id: string;
    previous_state_json: string | null;
    new_state_json: string | null;
    created_at: string;
}

export interface AdminConfiguration {
    project_name: string;
    access_token_expire_minutes: number;
    coastal_alert_radius_km: number;
}

export interface SystemHealth {
    status: string;
    app: string;
    version: string;
}

const ACCESS_TOKEN_KEY = "coastaleye_access_token";
const REFRESH_TOKEN_KEY = "coastaleye_refresh_token";
const STORED_USER_KEY = "coastaleye_user";

export const API_BASE_URL = (
    import.meta.env.VITE_API_BASE_URL ??
    (import.meta.env.DEV ? "" : "http://localhost:8000")
).replace(/\/+$/, "");

const API_V1_URL = `${API_BASE_URL}/api/v1`;

function getErrorMessage(data: unknown, fallback: string): string {
    if (typeof data === "string" && data.trim()) {
        return data;
    }

    if (data && typeof data === "object") {
        const detail = (data as { detail?: unknown }).detail;
        if (typeof detail === "string") {
            return detail;
        }
        if (Array.isArray(detail)) {
            return detail
                .map((item: unknown) => {
                    if (typeof item === "string") {
                        return item;
                    }
                    if (item && typeof item === "object") {
                        const message = (item as { msg?: unknown }).msg;
                        if (typeof message === "string") {
                            return message;
                        }
                    }
                    return JSON.stringify(item);
                })
                .join("; ");
        }

        const message = (data as { message?: unknown }).message;
        if (typeof message === "string") {
            return message;
        }
    }

    return fallback;
}

async function request<T>(
    path: string,
    options: RequestInit = {},
): Promise<T> {
    const headers = new Headers(options.headers);
    headers.set("Accept", "application/json");

    if (
        options.body !== undefined &&
        !(options.body instanceof FormData) &&
        !headers.has("Content-Type")
    ) {
        headers.set("Content-Type", "application/json");
    }

    const token = getAccessToken();
    if (token && !headers.has("Authorization")) {
        headers.set("Authorization", `Bearer ${token}`);
    }

    let response: Response;
    try {
        response = await fetch(`${API_V1_URL}${path}`, {
            ...options,
            headers,
        });
    } catch (error) {
        if (error instanceof TypeError) {
            throw new Error(
                `Could not connect to the CoastalEye API${API_BASE_URL ? ` at ${API_BASE_URL}` : ""}. Check that the backend is running and the API URL or development proxy is correct.`,
            );
        }
        throw error;
    }

    const responseText = await response.text();
    let data: unknown = null;
    if (responseText) {
        try {
            data = JSON.parse(responseText);
        } catch {
            data = responseText;
        }
    }

    if (!response.ok) {
        if (
            response.status === 401 &&
            headers.has("Authorization")
        ) {
            logout();
            window.dispatchEvent(
                new CustomEvent("coastaleye:unauthorized", {
                    detail: { sessionExpired: true },
                }),
            );
        }
        throw new Error(
            getErrorMessage(data, `Request failed (${response.status}).`),
        );
    }

    if (response.status === 204) {
        return null as T;
    }

    if (data === null) {
        throw new Error("The API returned an empty response.");
    }

    return data as T;
}

export function getAccessToken(): string | null {
    return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getStoredUser(): StoredUser | null {
    const value = localStorage.getItem(STORED_USER_KEY);
    if (!value) {
        return null;
    }

    try {
        const user: unknown = JSON.parse(value);
        if (
            user &&
            typeof user === "object" &&
            typeof (user as StoredUser).user_id === "number" &&
            typeof (user as StoredUser).email === "string" &&
            typeof (user as StoredUser).role === "string"
        ) {
            return user as StoredUser;
        }
    } catch {
        localStorage.removeItem(STORED_USER_KEY);
        return null;
    }

    localStorage.removeItem(STORED_USER_KEY);
    return null;
}

export function logout(): void {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    localStorage.removeItem(STORED_USER_KEY);
}

export async function login(
    email: string,
    password: string,
): Promise<LoginResponse> {
    const result = await request<LoginResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
    });

    if (
        !result.access_token ||
        typeof result.user_id !== "number" ||
        !result.email ||
        !result.role
    ) {
        throw new Error("The API returned an invalid login response.");
    }

    localStorage.setItem(ACCESS_TOKEN_KEY, result.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, result.refresh_token);
    localStorage.setItem(
        STORED_USER_KEY,
        JSON.stringify({
            user_id: result.user_id,
            email: result.email,
            role: result.role,
        }),
    );

    return result;
}

export async function register(
    registration: RegistrationRequest,
): Promise<LoginResponse> {
    const result = await request<LoginResponse>("/auth/register", {
        method: "POST",
        body: JSON.stringify(registration),
    });

    if (
        !result.access_token ||
        typeof result.user_id !== "number" ||
        !result.email ||
        !result.role
    ) {
        throw new Error("The API returned an invalid registration response.");
    }

    localStorage.setItem(ACCESS_TOKEN_KEY, result.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, result.refresh_token);
    localStorage.setItem(
        STORED_USER_KEY,
        JSON.stringify({
            user_id: result.user_id,
            email: result.email,
            role: result.role,
        }),
    );

    return result;
}

export async function getCurrentUser(): Promise<StoredUser> {
    const user = await request<{
        id: number;
        email: string;
        role: string;
        full_name?: string | null;
    }>("/users/me");

    const storedUser: StoredUser = {
        user_id: user.id,
        email: user.email,
        role: user.role,
    };
    localStorage.setItem(STORED_USER_KEY, JSON.stringify(storedUser));
    return storedUser;
}

export function getHazardEvents(limit = 50): Promise<HazardEvent[]> {
    return request<HazardEvent[]>(
        `/hazard-events/?limit=${encodeURIComponent(limit)}`,
    );
}

export function getNearbyHazardEvents(): Promise<HazardEvent[]> {
    return request<HazardEvent[]>("/hazard-events/nearby");
}

export async function getHazardEvent(
    eventId: number,
): Promise<HazardEvent> {
    return request<HazardEvent>(`/hazard-events/${eventId}`);
}

export async function getHazardEventSources(
    eventId: number,
): Promise<EventSource[]> {
    return request<EventSource[]>(`/hazard-events/${eventId}/sources`);
}

export async function getHazardEventDetail(
    eventId: number,
): Promise<HazardEventDetail> {
    const [event, sources] = await Promise.all([
        getHazardEvent(eventId),
        getHazardEventSources(eventId),
    ]);

    return { ...event, sources };
}

export async function reviewHazardEvent(
    eventId: number,
    moderatorNotes = "",
): Promise<HazardEvent> {
    return request<HazardEvent>(`/hazard-events/${eventId}/review`, {
        method: "PUT",
        body: JSON.stringify({
            status: "UNDER_REVIEW",
            moderator_notes: moderatorNotes || null,
        }),
    });
}

export async function verifyHazardEvent(
    eventId: number,
    moderatorNotes = "",
): Promise<HazardEvent> {
    return request<HazardEvent>(`/hazard-events/${eventId}/verify`, {
        method: "PUT",
        body: JSON.stringify({
            status: "VERIFIED",
            moderator_notes: moderatorNotes || null,
        }),
    });
}

export async function rejectHazardEvent(
    eventId: number,
    moderatorNotes = "",
): Promise<HazardEvent> {
    return request<HazardEvent>(`/hazard-events/${eventId}/reject`, {
        method: "PUT",
        body: JSON.stringify({
            status: "REJECTED",
            moderator_notes: moderatorNotes || null,
        }),
    });
}

export function getMonitoringLocation(): Promise<MonitoringSettings> {
    return request<MonitoringSettings>("/users/me/monitoring-location");
}

export function saveMonitoringLocation(
    location: MonitoringLocationInput,
): Promise<MonitoringSettings> {
    return request<MonitoringSettings>("/users/me/monitoring-location", {
        method: "PUT",
        body: JSON.stringify(location),
    });
}

export function getMyReports<T>(): Promise<T[]> {
    return request<T[]>("/reports/my?skip=0&limit=100");
}

export function getMyReport<T>(reportId: number): Promise<T> {
    return request<T>(`/reports/${reportId}`);
}

export interface ReportHistoryEvent {
    id: number;
    action: string;
    status: string | null;
    previous_status: string | null;
    created_at: string;
}

export interface ReportMediaEvidence {
    id: number;
    media_url: string;
    media_type: string;
    mime_type: string;
    file_size: number;
    original_filename: string;
    is_duplicate: boolean;
    created_at: string;
}

export interface ReportDuplicateMatch {
    matched_report_id: number;
    distance_km: number;
    time_difference_minutes: number;
    description_similarity: number;
    image_similarity: number;
    image_hash_distance: number | null;
    similarity: number;
    match_methods: string[];
}

export interface ReportVerificationEvidence {
    pipeline_version?: string;
    processing_status?: string;
    score_label?: string;
    image_analysis?: Array<{
        media_id?: number;
        status?: string;
        predicted_class?: string | null;
        confidence?: number | null;
        explanation?: string;
    }>;
    duplicate_analysis?: {
        status?: string;
        matches?: ReportDuplicateMatch[];
        automatic_rejection?: boolean;
    };
    text_analysis?: {
        status?: string;
        detected_hazard?: string | null;
        extracted_hazard_terms?: string[];
        severity_indicators?: Array<{ level: string; terms: string[] }>;
        location_reference?: {
            name: string;
            latitude: number;
            longitude: number;
        } | null;
        time_references?: string[];
        possible_contradiction?: boolean;
        relevance_score?: number | null;
        explanation?: string;
    };
    geographic_validation?: {
        status?: string;
        location_distance_km?: number | null;
        coastal_geofence?: string;
        explanation?: string;
    };
    temporal_validation?: {
        status?: string;
        age_days?: number | null;
        explanation?: string;
    };
    aggregation?: {
        assessment_score?: number | null;
        assessment_category?: string;
        recommendation?: string;
        supporting_reasons?: string[];
        confidence_reducing_reasons?: string[];
    };
}

export interface ModerationReport {
    id: number;
    report_number: string;
    user_id: number;
    title: string;
    hazard_type: string;
    severity: string;
    description: string;
    latitude: number;
    longitude: number;
    location_name: string | null;
    incident_datetime: string | null;
    status: string;
    ai_confidence_score: number;
    crowd_confidence_score: number;
    weather_validated: boolean;
    coins_rewarded: number;
    moderator_notes: string | null;
    created_at: string;
    updated_at: string;
    media: ReportMediaEvidence[];
    verification_processing_status: string | null;
    verification_result: ReportVerificationEvidence | null;
}

export interface ReportVerificationRun {
    id: number;
    report_id: number;
    requested_by_user_id: number | null;
    attempt: number;
    status: string;
    model_name: string;
    model_version: string;
    result: ReportVerificationEvidence | null;
    error_message: string | null;
    created_at: string;
    completed_at: string | null;
}

export function getReportHistory(
    reportId: number,
): Promise<ReportHistoryEvent[]> {
    return request<ReportHistoryEvent[]>(`/reports/${reportId}/history`);
}

export function getReportReviewQueue(
    skip = 0,
    limit = 50,
): Promise<ModerationReport[]> {
    return request<ModerationReport[]>(
        `/reports/review-queue?skip=${encodeURIComponent(skip)}&limit=${encodeURIComponent(limit)}`,
    );
}

export function getReportVerificationHistory(
    reportId: number,
): Promise<ReportVerificationRun[]> {
    return request<ReportVerificationRun[]>(
        `/reports/${reportId}/verification`,
    );
}

export function retryReportVerification(
    reportId: number,
): Promise<ModerationReport> {
    return request<ModerationReport>(
        `/reports/${reportId}/verification/retry`,
        { method: "POST" },
    );
}

export function decideReport(
    reportId: number,
    status: "VERIFIED" | "REJECTED" | "NEEDS_HUMAN_REVIEW",
    moderatorNotes: string,
): Promise<ModerationReport> {
    return request<ModerationReport>(`/reports/${reportId}/verify`, {
        method: "PUT",
        body: JSON.stringify({
            status,
            moderator_notes: moderatorNotes || null,
        }),
    });
}

export function cancelMyReport<T>(reportId: number): Promise<T> {
    return request<T>(`/reports/${reportId}/cancel`, {
        method: "POST",
    });
}

export function deleteReportMedia(
    reportId: number,
    mediaId: number,
): Promise<null> {
    return request<null>(`/reports/${reportId}/media/${mediaId}`, {
        method: "DELETE",
    });
}

export function getAdminUsers(
    skip = 0,
    limit = 100,
): Promise<AdminUser[]> {
    return request<AdminUser[]>(
        `/users/?skip=${encodeURIComponent(skip)}&limit=${encodeURIComponent(limit)}`,
    );
}

export function getOperationalAlerts(): Promise<OperationalAlert[]> {
    return request<OperationalAlert[]>("/alerts/management");
}

export function updateAdminUserRole(
    userId: number,
    role: AdminAssignableRole,
): Promise<AdminUser> {
    return request<AdminUser>(`/users/${userId}/role`, {
        method: "PUT",
        body: JSON.stringify({ role }),
    });
}

export function updateAdminUserStatus(
    userId: number,
    isActive: boolean,
): Promise<AdminUser> {
    return request<AdminUser>(`/users/${userId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: isActive }),
    });
}

export function getAdminAuditLogs(
    skip = 0,
    limit = 50,
): Promise<AdminAuditLog[]> {
    return request<AdminAuditLog[]>(
        `/admin/audit-logs?skip=${encodeURIComponent(skip)}&limit=${encodeURIComponent(limit)}`,
    );
}

export function getAdminConfiguration(): Promise<AdminConfiguration> {
    return request<AdminConfiguration>("/admin/configuration");
}

export interface HazardPrediction {
    hazard_type: string;
    probability: number;
    risk_level: "LOW" | "MODERATE" | "HIGH" | "EXTREME";
    model_name: string;
    model_version: string;
    explanation: Record<string, unknown> | null;
}

export interface MultiHazardPrediction {
    latitude: number;
    longitude: number;
    location_name: string | null;
    cyclone_prediction: HazardPrediction;
    flood_prediction: HazardPrediction;
    wave_prediction: HazardPrediction;
    composite_risk_score: number;
    overall_risk_level: "LOW" | "MODERATE" | "HIGH" | "EXTREME";
    timestamp: string;
    probability_note: string;
    data_quality: {
        data_source: string;
        live_refresh_status: string;
        weather_observation_timestamp: string | null;
        ocean_observation_timestamp: string | null;
        weather_observation_age_minutes: number | null;
        ocean_observation_age_minutes: number | null;
        checkpoint_name: string | null;
        checkpoint_distance_km: number | null;
        used_fallback_inputs: string[];
        limitations: string[];
    };
}

export function getMultiHazardPrediction(
    latitude: number,
    longitude: number,
    locationName?: string,
    refreshWeather = false,
): Promise<MultiHazardPrediction> {
    const query = new URLSearchParams({
        latitude: String(latitude),
        longitude: String(longitude),
        refresh_weather: String(refreshWeather),
    });
    if (locationName) {
        query.set("location_name", locationName);
    }
    return request<MultiHazardPrediction>(
        `/predictions/multi-hazard?${query.toString()}`,
    );
}

export interface MapViewport {
    min_lat: number;
    max_lat: number;
    min_lon: number;
    max_lon: number;
}

export interface MapFilters {
    hazard_type?: string;
    status?: string;
    severity?: string;
    location_name?: string;
    start_date?: string;
    end_date?: string;
    limit?: number;
}

export interface MapReport {
    id: number;
    report_number: string;
    title: string | null;
    hazard_type: string;
    severity: string;
    latitude: number;
    longitude: number;
    location_name: string | null;
    status: string;
    created_at: string;
    description: string | null;
    ai_confidence_score: number | null;
    can_view_details: boolean;
}

export interface MapIncident {
    id: number;
    title: string;
    hazard_type: string;
    severity: string;
    latitude: number;
    longitude: number;
    location_name: string | null;
    status: string;
    description: string | null;
    confidence_score: number | null;
    source_count: number;
    created_at: string;
    last_updated: string;
}

export interface MapPrediction {
    id: number;
    hazard_type: string;
    latitude: number;
    longitude: number;
    location_name: string | null;
    probability: number;
    risk_level: string;
    composite_risk_score: number | null;
    overall_risk_level: string | null;
    model_name: string;
    model_version: string;
    timestamp: string;
    data_source: string | null;
    weather_observation_timestamp: string | null;
    ocean_observation_timestamp: string | null;
    used_fallback_inputs: string[];
    limitations: string[];
    explanation: Record<string, unknown>;
}

export interface MapWeatherObservation {
    id: number;
    latitude: number;
    longitude: number;
    location_name: string | null;
    timestamp: string;
    source: string;
    temperature: number | null;
    humidity: number | null;
    pressure: number | null;
    wind_speed: number | null;
    wind_direction: number | null;
    rainfall: number | null;
    wave_height: number | null;
    wave_period: number | null;
    tide_level: number | null;
}

export interface MapAlert {
    id: number;
    title: string;
    description: string;
    hazard_type: string;
    severity: string;
    center_latitude: number;
    center_longitude: number;
    radius_km: number;
    target_region_name: string | null;
    issuer_role: string;
    created_at: string;
    expires_at: string | null;
}

export interface MapCheckpoint {
    name: string;
    latitude: number;
    longitude: number;
    source: string;
}

export interface MapLayers {
    generated_at: string;
    reports: MapReport[];
    incidents: MapIncident[];
    predictions: MapPrediction[];
    weather_observations: MapWeatherObservation[];
    alerts: MapAlert[];
    checkpoints: MapCheckpoint[];
}

export interface MapAnalyticsTrendDay {
    date: string;
    coastal_flood_reports: number;
    high_wave_reports: number;
    cyclone_reports: number;
    coastal_erosion_reports: number;
    verified_incidents: number;
}

export interface MapAnalytics {
    generated_at: string;
    range_start: string;
    range_end: string;
    trends: MapAnalyticsTrendDay[];
    risk_distribution: {
        low: number;
        medium: number;
        high: number;
        total: number;
    };
    hazard_distribution: Array<{
        hazard_type: string;
        count: number;
    }>;
    statistics: {
        total_reports: number;
        verified_incidents: number;
        pending_reports: number;
        flagged_reports: number | null;
        active_alerts: number;
    };
    recent_activity: Array<{
        id: string;
        source_type: "report" | "incident";
        hazard_type: string;
        location_name: string | null;
        occurred_at: string;
        verification_status: string;
        severity: string | null;
    }>;
    flagged_reports_available: boolean;
}

export function getMapLayers(
    viewport: MapViewport,
    filters: MapFilters = {},
): Promise<MapLayers> {
    const query = new URLSearchParams();
    Object.entries({ ...viewport, ...filters }).forEach(([key, value]) => {
        if (value !== undefined && value !== "") {
            query.set(key, String(value));
        }
    });
    return request<MapLayers>(`/map/layers?${query.toString()}`);
}

export function getMapAnalytics(
    viewport: MapViewport,
): Promise<MapAnalytics> {
    const query = new URLSearchParams();
    Object.entries(viewport).forEach(([key, value]) => {
        query.set(key, String(value));
    });
    return request<MapAnalytics>(`/map/analytics?${query.toString()}`);
}

export async function getSystemHealth(): Promise<SystemHealth> {
    let response: Response;
    try {
        response = await fetch(`${API_BASE_URL}/health`, {
            headers: { Accept: "application/json" },
        });
    } catch (error) {
        if (error instanceof TypeError) {
            throw new Error("Could not connect to the CoastalEye API.");
        }
        throw error;
    }

    if (!response.ok) {
        throw new Error(`System health check failed (${response.status}).`);
    }

    const data: unknown = await response.json();
    if (
        !data ||
        typeof data !== "object" ||
        typeof (data as SystemHealth).status !== "string" ||
        typeof (data as SystemHealth).app !== "string" ||
        typeof (data as SystemHealth).version !== "string"
    ) {
        throw new Error("The API returned an invalid health response.");
    }

    return data as SystemHealth;
}
