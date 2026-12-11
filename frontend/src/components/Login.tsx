import { useState } from "react";
import type { FormEvent } from "react";
import { login } from "../services/api";
import { validateEmailDomain } from "../utils/emailValidation";

interface LoginProps {
    onLogin: (user: {
        user_id: number;
        email: string;
        role: string;
    }) => void;
    sessionExpired?: boolean;
}

export default function Login({ onLogin, sessionExpired = false }: LoginProps) {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [showPassword, setShowPassword] = useState(false);

    async function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        setError("");
        const emailValidationError = validateEmailDomain(email);
        if (emailValidationError) {
            setError(emailValidationError);
            return;
        }
        setLoading(true);

        try {
            const response = await login(email, password);

            onLogin({
                user_id: response.user_id,
                email: response.email,
                role: response.role,
            });
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Login failed."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="login-page">
            <div className="login-card">
                <div className="login-logo">C</div>

                <h1>CoastalEye</h1>

                <p className="login-subtitle">
                    Secure Coastal Hazard Platform
                </p>

                {sessionExpired && (
                    <div className="login-session-message">
                        Your session expired. Please sign in again.
                    </div>
                )}

                <form onSubmit={handleSubmit}>
                    <label>Email</label>

                    <input
                        type="email"
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        placeholder="moderator@example.com"
                        required
                    />

                    <label>Password</label>

                    <div className="password-field">
                        <input
                            type={showPassword ? "text" : "password"}
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            placeholder="Enter your password"
                            required
                        />
                        <button
                            type="button"
                            className="password-toggle"
                            onClick={() => setShowPassword((visible) => !visible)}
                            aria-label={showPassword ? "Hide password" : "Show password"}
                        >
                            {showPassword ? "Hide" : "Show"}
                        </button>
                    </div>

                    {error && (
                        <div className="login-error">
                            {error}
                        </div>
                    )}

                    <button
                        type="submit"
                        disabled={loading}
                    >
                        {loading ? "Signing in..." : "Sign In"}
                    </button>
                </form>
                <p className="auth-link">
                    New citizen? <a href="/register">Create an account</a>
                </p>
            </div>
        </div>
    );
}