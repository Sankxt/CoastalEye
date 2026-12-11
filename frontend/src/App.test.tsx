import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import App from "./App";

const authState = vi.hoisted(() => ({ role: "SUPER_ADMIN" }));

vi.mock("./auth/AuthContext", () => ({
    useAuth: () => ({
        user: {
            user_id: 7,
            email: "root@example.org",
            role: authState.role,
        },
        isAuthenticated: true,
        isLoading: false,
        sessionExpired: false,
        logout: vi.fn(),
    }),
}));

vi.mock("./components/CoastalMapDashboard", async () => {
    const React = await import("react");
    return {
        default: ({ userRole }: { userRole: string }) =>
            React.createElement("h1", null, `Map dashboard: ${userRole}`),
    };
});

describe("role-based dashboards", () => {
    afterEach(() => {
        cleanup();
        vi.restoreAllMocks();
        vi.unstubAllGlobals();
    });

    beforeEach(() => {
        authState.role = "SUPER_ADMIN";
        vi.stubGlobal("localStorage", {
            getItem: vi.fn(() => "test-token"),
            setItem: vi.fn(),
            removeItem: vi.fn(),
            clear: vi.fn(),
        });
        vi.spyOn(globalThis, "fetch").mockImplementation(() =>
            Promise.resolve(new Response(JSON.stringify([]), {
                status: 200,
                headers: { "Content-Type": "application/json" },
            })),
        );
    });

    it("routes SUPER_ADMIN to the separate administration console", async () => {
        render(
            <MemoryRouter initialEntries={["/admin"]}>
                <App />
            </MemoryRouter>,
        );

        expect(await screen.findByText("Super Admin Console")).toBeTruthy();
        expect(screen.queryByText("Moderator Dashboard")).toBeNull();
        expect(screen.getByRole("button", { name: /Hazard review/ })).toBeTruthy();
    });

    it("routes ADMIN to a separate operations dashboard", async () => {
        authState.role = "ADMIN";
        render(
            <MemoryRouter initialEntries={["/administrator"]}>
                <App />
            </MemoryRouter>,
        );

        expect(await screen.findByRole("heading", { name: "Admin Operations" })).toBeTruthy();
        expect(screen.getByRole("button", { name: "Accounts & roles" })).toBeTruthy();
        expect(screen.getByRole("button", { name: /Active alerts/ })).toBeTruthy();
        expect(screen.queryByText("Super Admin Console")).toBeNull();
        expect(screen.queryByText("Audit history")).toBeNull();
        expect(screen.queryByText("System configuration")).toBeNull();
    });

    it("allows administrator roles to open the citizen report review queue", async () => {
        render(
            <MemoryRouter initialEntries={["/moderator/reports"]}>
                <App />
            </MemoryRouter>,
        );

        expect(await screen.findByRole("heading", {
            name: "Citizen Report Verification",
        })).toBeTruthy();
        expect(screen.getByText("No reports currently need review.")).toBeTruthy();
    });

    it("does not expose the moderator report queue to citizens", async () => {
        authState.role = "CITIZEN";
        render(
            <MemoryRouter initialEntries={["/moderator/reports"]}>
                <App />
            </MemoryRouter>,
        );

        expect(await screen.findByText("Access Denied")).toBeTruthy();
        expect(screen.queryByRole("heading", {
            name: "Citizen Report Verification",
        })).toBeNull();
    });

    it("routes authority accounts to the role-aware coastal map", async () => {
        authState.role = "AUTHORITY";
        render(
            <MemoryRouter initialEntries={["/"]}>
                <App />
            </MemoryRouter>,
        );

        expect(await screen.findByText("Map dashboard: AUTHORITY")).toBeTruthy();
    });
});
