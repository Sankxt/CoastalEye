import {
    createContext,
    useContext,
    useEffect,
    useState,
    type ReactNode,
} from "react";
import {
    getAccessToken,
    getCurrentUser,
    getStoredUser,
    login as apiLogin,
    logout as apiLogout,
    register as apiRegister,
    type RegistrationRequest,
    type StoredUser,
} from "../services/api";

interface AuthContextValue {
    user: StoredUser | null;
    isAuthenticated: boolean;
    isLoading: boolean;
    sessionExpired: boolean;
    login: (email: string, password: string) => Promise<StoredUser>;
    register: (registration: RegistrationRequest) => Promise<StoredUser>;
    logout: () => void;
    refreshUser: () => Promise<StoredUser>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<StoredUser | null>(
        getStoredUser(),
    );
    const [isLoading, setIsLoading] = useState(
        Boolean(getAccessToken()),
    );
    const [sessionExpired, setSessionExpired] = useState(false);

    async function refreshUser(): Promise<StoredUser> {
        const restored = await getCurrentUser();
        setUser(restored);
        setSessionExpired(false);
        return restored;
    }

    useEffect(() => {
        let cancelled = false;

        async function restore() {
            if (!getAccessToken()) {
                setIsLoading(false);
                return;
            }

            try {
                await refreshUser();
            } catch {
                if (!cancelled) {
                    apiLogout();
                    setUser(null);
                    setSessionExpired(true);
                }
            } finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        }

        restore();

        function handleUnauthorized() {
            apiLogout();
            setUser(null);
            setSessionExpired(true);
        }

        window.addEventListener(
            "coastaleye:unauthorized",
            handleUnauthorized,
        );
        return () => {
            cancelled = true;
            window.removeEventListener(
                "coastaleye:unauthorized",
                handleUnauthorized,
            );
        };
    }, []);

    async function login(email: string, password: string) {
        const response = await apiLogin(email, password);
        const authenticatedUser: StoredUser = {
            user_id: response.user_id,
            email: response.email,
            role: response.role,
        };
        setUser(authenticatedUser);
        setSessionExpired(false);
        return authenticatedUser;
    }

    async function register(registration: RegistrationRequest) {
        const response = await apiRegister(registration);
        const authenticatedUser: StoredUser = {
            user_id: response.user_id,
            email: response.email,
            role: response.role,
        };
        setUser(authenticatedUser);
        setSessionExpired(false);
        return authenticatedUser;
    }

    function logout() {
        apiLogout();
        setUser(null);
        setSessionExpired(false);
    }

    return (
        <AuthContext.Provider
            value={{
                user,
                isAuthenticated: Boolean(user),
                isLoading,
                sessionExpired,
                login,
                register,
                logout,
                refreshUser,
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error("useAuth must be used inside AuthProvider.");
    }
    return context;
}
