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

const ACCESS_TOKEN_KEY = "coastaleye_access_token";
const REFRESH_TOKEN_KEY = "coastaleye_refresh_token";
const STORED_USER_KEY = "coastaleye_user";

export const API_BASE_URL = (
    import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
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
                `Could not connect to the CoastalEye API at ${API_BASE_URL}. Check that the backend is running and VITE_API_BASE_URL is correct.`,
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
