import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "../auth/AuthContext";
import Login from "./Login";
import Register from "./Register";

const authApi = vi.hoisted(() => ({
    getAccessToken: vi.fn(() => null),
    getCurrentUser: vi.fn(),
    getStoredUser: vi.fn(() => null),
    login: vi.fn(),
    logout: vi.fn(),
    register: vi.fn(),
}));

vi.mock("../services/api", () => authApi);

function AuthStatus() {
    const { user } = useAuth();
    return <div data-testid="auth-status">{user?.email ?? "signed out"}</div>;
}

describe("authentication pages", () => {
    beforeEach(() => {
        authApi.getAccessToken.mockReturnValue(null);
        authApi.getStoredUser.mockReturnValue(null);
        authApi.login.mockReset();
        authApi.register.mockReset();
    });

    afterEach(() => {
        cleanup();
    });

    it("renders login fields and toggles password visibility", async () => {
        render(
            <AuthProvider>
                <Login onLogin={vi.fn()} />
            </AuthProvider>,
        );

        expect(screen.getByText("Secure Coastal Hazard Platform")).toBeTruthy();
        const password = screen.getByPlaceholderText("Enter your password");
        expect(password.getAttribute("type")).toBe("password");

        await userEvent.click(screen.getByRole("button", { name: "Show password" }));
        expect(password.getAttribute("type")).toBe("text");
    });

    it("validates matching passwords on registration", async () => {
        render(
            <AuthProvider>
                <Register onRegister={vi.fn()} />
            </AuthProvider>,
        );

        await userEvent.type(screen.getByLabelText("Full name"), "Citizen Test");
        await userEvent.type(screen.getByLabelText("Email"), "citizen@example.org");
        await userEvent.type(screen.getByLabelText("Password"), "Citizen123!");
        await userEvent.type(screen.getByLabelText("Confirm password"), "Different123!");
        await userEvent.click(screen.getByRole("button", { name: "Create account" }));

        expect(screen.getByText("Password confirmation does not match.")).toBeTruthy();
    });

    it("updates authenticated state immediately after login", async () => {
        const authenticatedUser = {
            user_id: 23,
            email: "citizen@example.org",
            role: "CITIZEN",
            access_token: "access-token",
            refresh_token: "refresh-token",
            token_type: "bearer",
        };
        authApi.login.mockResolvedValue(authenticatedUser);
        const onLogin = vi.fn();

        render(
            <AuthProvider>
                <Login onLogin={onLogin} />
                <AuthStatus />
            </AuthProvider>,
        );

        await userEvent.type(
            screen.getByPlaceholderText("moderator@example.com"),
            authenticatedUser.email,
        );
        await userEvent.type(
            screen.getByPlaceholderText("Enter your password"),
            "Citizen123!",
        );
        await userEvent.click(screen.getByRole("button", { name: "Sign In" }));

        expect(
            (await screen.findByTestId("auth-status")).textContent,
        ).toBe(authenticatedUser.email);
        expect(onLogin).toHaveBeenCalledWith({
            user_id: authenticatedUser.user_id,
            email: authenticatedUser.email,
            role: authenticatedUser.role,
        });
    });

    it("updates authenticated state immediately after registration", async () => {
        const authenticatedUser = {
            user_id: 24,
            email: "new-citizen@example.org",
            role: "CITIZEN",
            access_token: "access-token",
            refresh_token: "refresh-token",
            token_type: "bearer",
        };
        authApi.register.mockResolvedValue(authenticatedUser);
        const onRegister = vi.fn();

        render(
            <AuthProvider>
                <Register onRegister={onRegister} />
                <AuthStatus />
            </AuthProvider>,
        );

        await userEvent.type(screen.getByLabelText("Full name"), "Citizen Test");
        await userEvent.type(
            screen.getByLabelText("Email"),
            authenticatedUser.email,
        );
        await userEvent.type(screen.getByLabelText("Password"), "Citizen123!");
        await userEvent.type(
            screen.getByLabelText("Confirm password"),
            "Citizen123!",
        );
        await userEvent.click(
            screen.getByRole("button", { name: "Create account" }),
        );

        expect(
            (await screen.findByTestId("auth-status")).textContent,
        ).toBe(authenticatedUser.email);
        expect(onRegister).toHaveBeenCalledWith({
            user_id: authenticatedUser.user_id,
            email: authenticatedUser.email,
            role: authenticatedUser.role,
        });
    });
});
