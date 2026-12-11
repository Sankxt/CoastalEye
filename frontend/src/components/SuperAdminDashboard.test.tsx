import {
    cleanup,
    fireEvent,
    render,
    screen,
    waitFor,
} from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import SuperAdminDashboard from "./SuperAdminDashboard";
import {
    getAdminAuditLogs,
    getAdminConfiguration,
    getAdminUsers,
    getSystemHealth,
    updateAdminUserRole,
    updateAdminUserStatus,
} from "../services/api";

vi.mock("../services/api", () => ({
    getAdminAuditLogs: vi.fn(),
    getAdminConfiguration: vi.fn(),
    getAdminUsers: vi.fn(),
    getSystemHealth: vi.fn(),
    updateAdminUserRole: vi.fn(),
    updateAdminUserStatus: vi.fn(),
}));

const superAdmin = {
    user_id: 1,
    email: "root@example.org",
    role: "SUPER_ADMIN",
};

const citizen = {
    id: 2,
    uuid: "citizen-uuid",
    email: "citizen@example.org",
    full_name: "Citizen User",
    role: "CITIZEN",
    is_active: true,
    phone_number: null,
    trust_score: 50,
    coins: 0,
    total_reports: 0,
    verified_reports: 0,
    created_at: "2026-12-11T00:00:00",
    updated_at: "2026-12-11T00:00:00",
};

describe("SuperAdminDashboard", () => {
    afterEach(() => {
        cleanup();
    });

    beforeEach(() => {
        vi.clearAllMocks();
        vi.mocked(getAdminUsers).mockResolvedValue([
            { ...citizen },
            { ...citizen, id: superAdmin.user_id, email: superAdmin.email, role: "SUPER_ADMIN" },
        ]);
        vi.mocked(updateAdminUserRole).mockImplementation(
            async (userId, role) => ({
                ...citizen,
                id: userId,
                role,
            }),
        );
        vi.mocked(updateAdminUserStatus).mockImplementation(
            async (userId, isActive) => ({
                ...citizen,
                id: userId,
                is_active: isActive,
            }),
        );
        vi.mocked(getAdminAuditLogs).mockResolvedValue([]);
        vi.mocked(getAdminConfiguration).mockResolvedValue({
            project_name: "CoastalEye Backend",
            access_token_expire_minutes: 30,
            coastal_alert_radius_km: 25,
        });
        vi.mocked(getSystemHealth).mockResolvedValue({
            status: "ok",
            app: "CoastalEye Backend",
            version: "1.0.0",
        });
    });

    it("shows account controls and saves the selected role", async () => {
        render(
            <SuperAdminDashboard
                user={superAdmin}
                onLogout={vi.fn()}
                onOpenModeratorDashboard={vi.fn()}
            />,
        );

        await screen.findByText("citizen@example.org · ID 2");
        fireEvent.change(screen.getByLabelText("Role for citizen@example.org"), {
            target: { value: "ADMIN" },
        });
        fireEvent.click(screen.getAllByRole("button", { name: "Save role" })[0]);

        await waitFor(() => {
            expect(updateAdminUserRole).toHaveBeenCalledWith(2, "ADMIN");
        });
        expect(await screen.findByText("Updated citizen@example.org to ADMIN.")).toBeTruthy();
        expect(screen.getAllByRole("button", { name: "Save role" })[0].hasAttribute("disabled")).toBe(true);
    });

    it("loads audit history and safe system details in their sections", async () => {
        render(
            <SuperAdminDashboard
                user={superAdmin}
                onLogout={vi.fn()}
                onOpenModeratorDashboard={vi.fn()}
            />,
        );

        await screen.findByText("citizen@example.org · ID 2");
        fireEvent.click(screen.getByRole("button", { name: /Audit history/ }));
        await waitFor(() => expect(getAdminAuditLogs).toHaveBeenCalled());

        fireEvent.click(screen.getByRole("button", { name: /System status/ }));
        expect(await screen.findByText("30 minutes")).toBeTruthy();
        expect(screen.getByText("25 km")).toBeTruthy();
        expect(getAdminConfiguration).toHaveBeenCalled();
        expect(getSystemHealth).toHaveBeenCalled();
    });

    it("deactivates another account after confirmation", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        render(
            <SuperAdminDashboard
                user={superAdmin}
                onLogout={vi.fn()}
                onOpenModeratorDashboard={vi.fn()}
            />,
        );

        await screen.findByText("citizen@example.org · ID 2");
        fireEvent.click(screen.getAllByRole("button", { name: "Deactivate" })[0]);

        await waitFor(() => {
            expect(updateAdminUserStatus).toHaveBeenCalledWith(2, false);
        });
        expect(await screen.findByText("citizen@example.org is now inactive.")).toBeTruthy();
    });
});
