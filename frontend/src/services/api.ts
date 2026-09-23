import type {
    HazardEvent,
    HazardEventDetail,
    EventSource,
} from "../types/hazardEvent";

const API_BASE_URL = "http://localhost:8000/api/v1";

const TOKEN_KEY = "coastaleye_access_token";
const USER_KEY = "coastaleye_current_user";

export interface LoginResponse {
    access_token: string;
    refresh_token: string;
    token_type: string;
    user_id: number;
    email: string;
    role: string;
}

export interface StoredUser {
    user_id: number;
    email: string;
    role: string;
}

/*
 * ============================================================
 * AUTHENTICATION TOKEN
 * ============================================================
 */

/*
 * Get the currently stored JWT access token.
 */
export function getAccessToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
}

/*
 * Store the JWT access token.
 */
export function setAccessToken(token: string): void {
    localStorage.setItem(TOKEN_KEY, token);
}

/*
 * Get the locally stored authenticated user.
 *
 * This is used only by the React frontend to restore
 * the correct dashboard after a page refresh.
 *
 * Backend authentication and authorization still use
 * the JWT access token.
 */
export function getStoredUser(): StoredUser | null {
    const storedUser = localStorage.getItem(USER_KEY);

    if (!storedUser) {
        return null;
    }

    try {
        const parsedUser = JSON.parse(storedUser);

        /*
         * Validate the stored object before using it.
         */
        if (
            !parsedUser ||
            typeof parsedUser !== "object" ||
            typeof parsedUser.user_id !== "number" ||
            typeof parsedUser.email !== "string" ||
            typeof parsedUser.role !== "string"
        ) {
            localStorage.removeItem(USER_KEY);

            return null;
        }

        return {
            user_id: parsedUser.user_id,
            email: parsedUser.email,
            role: parsedUser.role,
        };
    } catch {
        /*
         * Remove corrupted user data.
         */
        localStorage.removeItem(USER_KEY);

        return null;
    }
}

/*
 * Store basic authenticated user information.
 */
export function setStoredUser(
    user: StoredUser
): void {
    localStorage.setItem(
        USER_KEY,
        JSON.stringify(user)
    );
}

/*
 * Clear the stored frontend user.
 */
export function clearStoredUser(): void {
    localStorage.removeItem(USER_KEY);
}

/*
 * Clear both authentication token and frontend user data.
 *
 * This does NOT change the OAuth2/JWT implementation
 * on the backend.
 */
export function clearAccessToken(): void {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
}

/*
 * ============================================================
 * GENERIC API REQUEST
 * ============================================================
 */

async function request<T>(
    endpoint: string,
    options: RequestInit = {}
): Promise<T> {
    const token = getAccessToken();

    const headers: Record<string, string> = {
        "Content-Type": "application/json",
    };

    /*
     * Preserve any headers passed by the caller.
     */
    if (options.headers) {
        if (options.headers instanceof Headers) {
            options.headers.forEach(
                (value, key) => {
                    headers[key] = value;
                }
            );
        } else if (
            Array.isArray(options.headers)
        ) {
            options.headers.forEach(
                ([key, value]) => {
                    headers[key] = value;
                }
            );
        } else {
            Object.assign(
                headers,
                options.headers
            );
        }
    }

    /*
     * Add JWT authentication automatically.
     */
    if (token) {
        headers["Authorization"] =
            `Bearer ${token}`;
    }

    const response = await fetch(
        `${API_BASE_URL}${endpoint}`,
        {
            ...options,
            headers,
        }
    );

    if (!response.ok) {
        let errorMessage =
            `Request failed with status ${response.status}`;

        /*
         * Try to read FastAPI's JSON error response.
         */
        try {
            const errorData =
                await response.json();

            if (
                errorData &&
                typeof errorData.detail ===
                "string"
            ) {
                errorMessage =
                    errorData.detail;
            } else {
                errorMessage =
                    JSON.stringify(
                        errorData
                    );
            }
        } catch {
            /*
             * If the response is not JSON,
             * fall back to plain text.
             */
            try {
                const errorText =
                    await response.text();

                if (errorText) {
                    errorMessage =
                        errorText;
                }
            } catch {
                /*
                 * Keep the default HTTP error.
                 */
            }
        }

        /*
         * JWT missing or expired.
         *
         * Clear both token and stored user so
         * App.tsx can return to the login screen.
         */
        if (response.status === 401) {
            clearAccessToken();

            throw new Error(
                "Authentication required. Please log in again."
            );
        }

        /*
         * User authenticated but does not have
         * the required role/permission.
         */
        if (response.status === 403) {
            throw new Error(
                "You do not have permission to perform this action."
            );
        }

        throw new Error(errorMessage);
    }

    return response.json();
}

/*
 * ============================================================
 * AUTHENTICATION
 * ============================================================
 */

/*
 * Login user and store:
 *
 * 1. JWT access token
 * 2. Basic user information
 *
 * The backend OAuth2/JWT implementation is unchanged.
 */
export async function login(
    email: string,
    password: string
): Promise<LoginResponse> {
    /*
     * Login does not require an existing JWT.
     */
    const response = await fetch(
        `${API_BASE_URL}/auth/login`,
        {
            method: "POST",

            headers: {
                "Content-Type":
                    "application/json",
            },

            body: JSON.stringify({
                email,
                password,
            }),
        }
    );

    if (!response.ok) {
        let errorMessage =
            "Login failed.";

        try {
            const errorData =
                await response.json();

            if (
                errorData &&
                typeof errorData.detail ===
                "string"
            ) {
                errorMessage =
                    errorData.detail;
            }
        } catch {
            try {
                const errorText =
                    await response.text();

                if (errorText) {
                    errorMessage =
                        errorText;
                }
            } catch {
                /*
                 * Keep default login error.
                 */
            }
        }

        throw new Error(errorMessage);
    }

    const data =
        await response.json() as LoginResponse;

    /*
     * Save JWT.
     */
    setAccessToken(
        data.access_token
    );

    /*
     * Save authenticated user.
     *
     * App.tsx uses this information to determine
     * which dashboard should be displayed.
     */
    setStoredUser({
        user_id: data.user_id,
        email: data.email,
        role: data.role,
    });

    return data;
}

/*
 * Logout the current user.
 */
export function logout(): void {
    clearAccessToken();
}

/*
 * ============================================================
 * HAZARD EVENTS
 * ============================================================
 */

/*
 * Get recent correlated hazard events.
 *
 * Used by:
 * - Moderator Dashboard
 * - Citizen Dashboard
 */
export async function getHazardEvents(
    limit: number = 50
): Promise<HazardEvent[]> {
    return request<HazardEvent[]>(
        `/hazard-events/?limit=${limit}`
    );
}

/*
 * Get one hazard event.
 */
export async function getHazardEvent(
    eventId: number
): Promise<HazardEvent> {
    return request<HazardEvent>(
        `/hazard-events/${eventId}`
    );
}

/*
 * Get evidence sources attached to
 * a hazard event.
 */
export async function getHazardEventSources(
    eventId: number
): Promise<EventSource[]> {
    return request<EventSource[]>(
        `/hazard-events/${eventId}/sources`
    );
}

/*
 * Get event + evidence sources together.
 */
export async function getHazardEventDetail(
    eventId: number
): Promise<HazardEventDetail> {
    const [
        event,
        sources,
    ] = await Promise.all([
        getHazardEvent(eventId),
        getHazardEventSources(
            eventId
        ),
    ]);

    return {
        ...event,
        sources,
    };
}

/*
 * ============================================================
 * MODERATOR ACTIONS
 * ============================================================
 */

/*
 * Move an automatically detected event
 * into the moderator review state.
 */
export async function reviewHazardEvent(
    eventId: number,
    moderatorNotes: string = ""
): Promise<HazardEvent> {
    return request<HazardEvent>(
        `/hazard-events/${eventId}/review`,
        {
            method: "PUT",

            body: JSON.stringify({
                status: "UNDER_REVIEW",

                moderator_notes:
                    moderatorNotes ||
                    null,
            }),
        }
    );
}

/*
 * Verify a hazard event.
 */
export async function verifyHazardEvent(
    eventId: number,
    moderatorNotes: string = ""
): Promise<HazardEvent> {
    return request<HazardEvent>(
        `/hazard-events/${eventId}/verify`,
        {
            method: "PUT",

            body: JSON.stringify({
                status: "VERIFIED",

                moderator_notes:
                    moderatorNotes ||
                    null,
            }),
        }
    );
}

/*
 * Reject a hazard event.
 */
export async function rejectHazardEvent(
    eventId: number,
    moderatorNotes: string = ""
): Promise<HazardEvent> {
    return request<HazardEvent>(
        `/hazard-events/${eventId}/reject`,
        {
            method: "PUT",

            body: JSON.stringify({
                status: "REJECTED",

                moderator_notes:
                    moderatorNotes ||
                    null,
            }),
        }
    );
}