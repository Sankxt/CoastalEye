import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import MultiHazardPredictionCard from "./MultiHazardPredictionCard";
import { getMultiHazardPrediction } from "../services/api";

vi.mock("../services/api", () => ({
    getMultiHazardPrediction: vi.fn(),
}));

const mockPrediction = {
    latitude: 18.92,
    longitude: 72.83,
    location_name: "Mumbai",
    cyclone_prediction: {
        hazard_type: "CYCLONE",
        probability: 0.4,
        risk_level: "MODERATE" as const,
        model_name: "Cyclone model",
        model_version: "v1",
        explanation: null,
    },
    flood_prediction: {
        hazard_type: "COASTAL_FLOOD",
        probability: 0.65,
        risk_level: "HIGH" as const,
        model_name: "Flood model",
        model_version: "v1",
        explanation: null,
    },
    wave_prediction: {
        hazard_type: "HIGH_WAVE",
        probability: 0.2,
        risk_level: "LOW" as const,
        model_name: "Wave model",
        model_version: "v1",
        explanation: null,
    },
    composite_risk_score: 43.8,
    overall_risk_level: "MODERATE" as const,
    timestamp: "2026-12-11T09:00:00Z",
    probability_note: "Model estimates are not calibrated probabilities.",
    data_quality: {
        data_source: "OPEN_METEO_NEAREST_FIXED_CHECKPOINT",
        live_refresh_status: "UPDATED",
        weather_observation_timestamp: "2026-12-11T09:00:00Z",
        ocean_observation_timestamp: "2026-12-11T09:00:00Z",
        weather_observation_age_minutes: 5,
        ocean_observation_age_minutes: 5,
        checkpoint_name: "Mumbai Port",
        checkpoint_distance_km: 4.2,
        used_fallback_inputs: ["tide_level"],
        limitations: ["Prototype estimates only."],
    },
};

describe("MultiHazardPredictionCard", () => {
    afterEach(() => {
        cleanup();
        vi.clearAllMocks();
    });

    it("loads estimates and keeps the model data disclosure concise", async () => {
        vi.mocked(getMultiHazardPrediction).mockResolvedValue(mockPrediction);
        const user = userEvent.setup();
        render(<MultiHazardPredictionCard latitude={18.92} longitude={72.83} />);

        await user.click(screen.getByRole("button", { name: "Refresh and assess" }));

        expect(getMultiHazardPrediction).toHaveBeenCalledWith(
            18.92,
            72.83,
            undefined,
            true,
        );
        expect(await screen.findByText("43.8/100")).toBeTruthy();
        expect(screen.getByText(/Mumbai Port/)).toBeTruthy();
        expect(screen.getByText(/Assumed inputs:.*tide level/)).toBeTruthy();
        expect(screen.getByText(/generated synthetic samples/)).toBeTruthy();
        expect(screen.queryByText("Prototype estimates only.")).toBeNull();
        expect(screen.queryByText("Limitations and interpretation")).toBeNull();
    });

    it("shows a clear error if the prediction request fails", async () => {
        vi.mocked(getMultiHazardPrediction).mockRejectedValue(
            new Error("Prediction service unavailable."),
        );
        const user = userEvent.setup();
        render(<MultiHazardPredictionCard latitude={18.92} longitude={72.83} />);

        await user.click(screen.getByRole("button", { name: "Refresh and assess" }));

        expect((await screen.findByRole("alert")).textContent).toContain(
            "Prediction service unavailable.",
        );
    });
});
