import { useState, type FormEvent } from "react";
import { register } from "../services/api";
import { validateEmailDomain } from "../utils/emailValidation";

interface RegisterProps {
    onRegister: (user: {
        user_id: number;
        email: string;
        role: string;
    }) => void;
    sessionExpired?: boolean;
}

export default function Register({
    onRegister,
    sessionExpired = false,
}: RegisterProps) {
    const [fullName, setFullName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    function validate() {
        if (fullName.trim().length < 2) {
            return "Enter your full name.";
        }
        const emailValidationError = validateEmailDomain(email);
        if (emailValidationError) {
            return emailValidationError;
        }
        if (password.length < 8) {
            return "Password must be at least 8 characters.";
        }
        if (
            !/[A-Z]/.test(password) ||
            !/[a-z]/.test(password) ||
            !/[0-9]/.test(password) ||
            !/[^A-Za-z0-9]/.test(password)
        ) {
            return "Use uppercase, lowercase, a number, and a special character.";
        }
        if (password !== confirmPassword) {
            return "Password confirmation does not match.";
        }
        return null;
    }

    async function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setError("");

        const validationError = validate();
        if (validationError) {
            setError(validationError);
            return;
        }

        setLoading(true);
        try {
            const response = await register({
                full_name: fullName.trim(),
                email: email.trim(),
                password,
                confirm_password: confirmPassword,
            });
            onRegister({
                user_id: response.user_id,
                email: response.email,
                role: response.role,
            });
        } catch (err) {
            setError(err instanceof Error ? err.message : "Registration failed.");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="login-page">
            <div className="login-card register-card">
                <div className="login-logo">C</div>
                <h1>Create citizen account</h1>
                <p className="login-subtitle">Join CoastalEye hazard reporting</p>

                {sessionExpired && (
                    <div className="login-session-message">
                        Your previous session expired.
                    </div>
                )}

                <form onSubmit={handleSubmit}>
                    <label htmlFor="full-name">Full name</label>
                    <input
                        id="full-name"
                        type="text"
                        value={fullName}
                        onChange={(event) => setFullName(event.target.value)}
                        autoComplete="name"
                        required
                    />

                    <label htmlFor="register-email">Email</label>
                    <input
                        id="register-email"
                        type="email"
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        autoComplete="email"
                        required
                    />

                    <label htmlFor="register-password">Password</label>
                    <div className="password-field">
                        <input
                            id="register-password"
                            type={showPassword ? "text" : "password"}
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            autoComplete="new-password"
                            required
                        />
                        <button
                            type="button"
                            className="password-toggle"
                            onClick={() => setShowPassword((visible) => !visible)}
                            aria-label={showPassword ? "Hide passwords" : "Show passwords"}
                        >
                            {showPassword ? "Hide" : "Show"}
                        </button>
                    </div>

                    <label htmlFor="confirm-password">Confirm password</label>
                    <input
                        id="confirm-password"
                        type={showPassword ? "text" : "password"}
                        value={confirmPassword}
                        onChange={(event) => setConfirmPassword(event.target.value)}
                        autoComplete="new-password"
                        required
                    />

                    {error && <div className="login-error">{error}</div>}

                    <button type="submit" disabled={loading}>
                        {loading ? "Creating account..." : "Create account"}
                    </button>
                </form>

                <p className="auth-link">
                    Already have an account? <a href="/login">Sign in</a>
                </p>
            </div>
        </div>
    );
}
