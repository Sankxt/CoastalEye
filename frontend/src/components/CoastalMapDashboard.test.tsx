import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import CoastalMapDashboard from "./CoastalMapDashboard";
import { getMapAnalytics, getMapLayers, type MapAnalytics } from "../services/api";

const mockMapData = {
    generated_at: "2026-12-11T09:00:00Z",
    reports: [],
    incidents: [],
    predictions: [{
        id: 21,
        hazard_type: "CYCLONE",
        latitude: 18.92,
        longitude: 72.83,
        location_name: "Mumbai",
        probability: 0.4,
        risk_level: "MODERATE",
        composite_risk_score: 43.8,
        overall_risk_level: "MODERATE",
        model_name: "Cyclone model",
        model_version: "v1",
        timestamp: "2026-12-11T09:00:00Z",
        data_source: "FALLBACK_ASSUMPTIONS",
        weather_observation_timestamp: null,
        ocean_observation_timestamp: null,
        used_fallback_inputs: ["pressure_drop_per_hour"],
        limitations: ["Prototype estimates only."],
        explanation: {},
    }],
    weather_observations: [],
    alerts: [],
    checkpoints: [],
};

const viewport = {
    min_lat: 18,
    max_lat: 20,
    min_lon: 72,
    max_lon: 74,
};

const mockAnalytics: MapAnalytics = {
    generated_at: "2026-12-11T12:00:00Z",
    range_start: "2026-12-05T00:00:00Z",
    range_end: "2026-12-11T12:00:00Z",
    trends: Array.from({ length: 7 }, (_, index) => ({
        date: `2026-12-${String(index + 5).padStart(2, "0")}`,
        coastal_flood_reports: index === 6 ? 2 : 0,
        high_wave_reports: 0,
        cyclone_reports: 0,
        coastal_erosion_reports: 0,
        verified_incidents: index === 6 ? 1 : 0,
    })),
    risk_distribution: { low: 2, medium: 1, high: 1, total: 4 },
    hazard_distribution: [{ hazard_type: "COASTAL_FLOOD", count: 2 }],
    statistics: {
        total_reports: 2,
        verified_incidents: 1,
        pending_reports: 1,
        flagged_reports: null,
        active_alerts: 1,
    },
    recent_activity: [{
        id: "report-1",
        source_type: "report",
        hazard_type: "COASTAL_FLOOD",
        location_name: "Mumbai",
        occurred_at: "2026-12-11T10:00:00Z",
        verification_status: "NEEDS_HUMAN_REVIEW",
        severity: "HIGH",
    }],
    flagged_reports_available: false,
};

vi.mock("../services/api", () => ({
    getMapAnalytics: vi.fn(),
    getMapLayers: vi.fn(),
}));

vi.mock("./HazardMap", async () => {
    const React = await import("react");
    return {
        default: (props: {
            mapLayers: typeof mockMapData | null;
            layerVisibility: { cyclone: boolean };
            onViewportChange: (bounds: typeof viewport) => void;
            onSelectFeature: (selection: {
                kind: "prediction";
                data: typeof mockMapData.predictions[number];
            }) => void;
        }) => React.createElement(
            "div",
            { "data-testid": "map-renderer" },
            React.createElement(
                "button",
                {
                    type: "button",
                    onClick: () => props.onViewportChange(viewport),
                },
                "Load viewport",
            ),
            React.createElement(
                "button",
                {
                    type: "button",
                    onClick: () => props.onSelectFeature({
                        kind: "prediction",
                        data: mockMapData.predictions[0],
                    }),
                },
                "Select cyclone marker",
            ),
            React.createElement(
                "span",
                { "data-testid": "cyclone-layer-state" },
                String(props.layerVisibility.cyclone),
            ),
            React.createElement(
                "span",
                { "data-testid": "loaded-prediction-count" },
                String(props.mapLayers?.predictions.length ?? 0),
            ),
        ),
    };
});

describe("CoastalMapDashboard", () => {
    beforeEach(() => {
        vi.mocked(getMapLayers).mockResolvedValue(mockMapData);
        vi.mocked(getMapAnalytics).mockResolvedValue(mockAnalytics);
    });

    afterEach(() => {
        cleanup();
        vi.clearAllMocks();
    });

    it("loads bounded map data, applies backend filters, and shows selected prediction details", async () => {
        const user = userEvent.setup();
        render(<CoastalMapDashboard userRole="CITIZEN" />);

        await user.click(screen.getByRole("button", { name: "Load viewport" }));
        await waitFor(() => {
            expect(getMapLayers).toHaveBeenLastCalledWith(
                viewport,
                { limit: 50 },
            );
            expect(getMapAnalytics).toHaveBeenLastCalledWith(viewport);
        });
        expect(screen.getByTestId("loaded-prediction-count").textContent).toBe("1");
        expect(screen.getByRole("heading", {
            name: "Hazard trends · last 7 days",
        })).toBeTruthy();
        expect(screen.getByLabelText(
            "2026-12-11: Coastal flooding reports — 2",
        )).toBeTruthy();
        expect(screen.getByLabelText("Low risk: 2 (50.0%)")).toBeTruthy();
        expect(screen.queryByText("Select a map marker")).toBeNull();

        await user.selectOptions(screen.getByLabelText("Hazard type"), "CYCLONE");
        await waitFor(() => {
            expect(getMapLayers).toHaveBeenLastCalledWith(
                viewport,
                { hazard_type: "CYCLONE", limit: 50 },
            );
        });

        await user.type(screen.getByLabelText("Coastal location"), "Mumbai");
        await waitFor(() => {
            expect(getMapLayers).toHaveBeenLastCalledWith(
                viewport,
                {
                    hazard_type: "CYCLONE",
                    location_name: "Mumbai",
                    limit: 50,
                },
            );
        });

        await user.click(screen.getByRole("button", {
            name: "Select cyclone marker",
        }));
        expect(screen.getByText("Model estimate · not a confirmed incident")).toBeTruthy();
        expect(screen.getByText(/Fallback assumptions: pressure_drop_per_hour/)).toBeTruthy();
        expect(screen.getByText(/not a calibrated forecast or official warning/)).toBeTruthy();
        await user.click(screen.getByRole("button", {
            name: "Close details and return to analytics",
        }));
        expect(screen.getByRole("heading", { name: "Area analytics" })).toBeTruthy();
        expect(screen.queryByText("Select a map marker")).toBeNull();
    });

    it("shows loading and empty-data messaging without invented analytics", async () => {
        vi.mocked(getMapAnalytics).mockResolvedValue({
            ...mockAnalytics,
            trends: mockAnalytics.trends.map((day) => ({
                ...day,
                coastal_flood_reports: 0,
                high_wave_reports: 0,
                cyclone_reports: 0,
                coastal_erosion_reports: 0,
                verified_incidents: 0,
            })),
            risk_distribution: { low: 0, medium: 0, high: 0, total: 0 },
            hazard_distribution: [],
            statistics: {
                total_reports: 0,
                verified_incidents: 0,
                pending_reports: 0,
                flagged_reports: null,
                active_alerts: 0,
            },
            recent_activity: [],
        });
        const user = userEvent.setup();
        render(<CoastalMapDashboard userRole="CITIZEN" />);
        await user.click(screen.getByRole("button", { name: "Load viewport" }));

        expect(await screen.findAllByText(
            "Insufficient data for this analysis.",
        )).toHaveLength(4);
        expect(screen.getByText("Not tracked")).toBeTruthy();
    });

    it("allows layers to be independently switched", async () => {
        const user = userEvent.setup();
        render(<CoastalMapDashboard userRole="CITIZEN" />);

        await user.click(screen.getByLabelText("Cyclone estimates"));

        expect(screen.getByTestId("cyclone-layer-state").textContent).toBe("false");
    });

    it("shows loading and a visible retryable error when the map API fails", async () => {
        let rejectRequest: (error: Error) => void = () => undefined;
        vi.mocked(getMapLayers).mockImplementation(
            () => new Promise((_, reject) => {
                rejectRequest = reject;
            }),
        );
        const user = userEvent.setup();
        render(<CoastalMapDashboard userRole="MODERATOR" />);

        await user.click(screen.getByRole("button", { name: "Load viewport" }));
        expect(await screen.findByText("Updating map data…")).toBeTruthy();

        rejectRequest(new Error("Map API unavailable."));
        expect(await screen.findByRole("alert")).toBeTruthy();
        expect(screen.getByRole("alert").textContent).toContain(
            "Map API unavailable.",
        );
        expect(screen.getByRole("button", { name: "Retry" })).toBeTruthy();
    });
});
