import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import ReportHazard from "./ReportHazard";

describe("ReportHazard location entry", () => {
    afterEach(() => {
        cleanup();
        vi.unstubAllGlobals();
    });

    it("submits manually entered coordinates without requesting GPS", async () => {
        vi.stubGlobal("localStorage", {
            getItem: vi.fn(() => "test-token"),
            setItem: vi.fn(),
            removeItem: vi.fn(),
            clear: vi.fn(),
        });
        const fetchMock = vi.fn().mockResolvedValue(
            new Response(
                JSON.stringify({ id: 21, report_number: "CE-TEST-21" }),
                { status: 201, headers: { "Content-Type": "application/json" } },
            ),
        );
        vi.stubGlobal("fetch", fetchMock);
        const geolocation = vi.fn();
        vi.stubGlobal("navigator", {
            ...window.navigator,
            geolocation: { getCurrentPosition: geolocation },
        });

        render(<ReportHazard onClose={vi.fn()} />);
        const user = userEvent.setup();

        await user.type(screen.getByLabelText("Incident title"), "High water near pier");
        await user.type(screen.getByLabelText("Description"), "Water crossed the coastal road this morning.");
        await user.type(screen.getByLabelText("Latitude"), "18.922");
        await user.type(screen.getByLabelText("Longitude"), "72.8347");
        await user.click(screen.getByRole("button", { name: "Submit Report" }));

        await waitFor(() => expect(fetchMock).toHaveBeenCalledOnce());
        const [, request] = fetchMock.mock.calls[0];
        const body = JSON.parse(String(request?.body));
        expect(body.latitude).toBe(18.922);
        expect(body.longitude).toBe(72.8347);
        expect(geolocation).not.toHaveBeenCalled();
    });

    it("fills both coordinate fields from one GPS capture", async () => {
        const getCurrentPosition = vi.fn((success: PositionCallback) => {
            success({
                coords: {
                    latitude: 18.922,
                    longitude: 72.8347,
                    accuracy: 12,
                    altitude: null,
                    altitudeAccuracy: null,
                    heading: null,
                    speed: null,
                },
                timestamp: Date.now(),
            } as GeolocationPosition);
        });
        vi.stubGlobal("navigator", {
            ...window.navigator,
            geolocation: { getCurrentPosition },
        });

        render(<ReportHazard onClose={vi.fn()} />);
        await userEvent.click(screen.getByRole("button", { name: "Detect Location" }));

        await waitFor(() => {
            expect((screen.getByLabelText("Latitude") as HTMLInputElement).value).toBe("18.922");
            expect((screen.getByLabelText("Longitude") as HTMLInputElement).value).toBe("72.8347");
        });
        expect(getCurrentPosition).toHaveBeenCalledOnce();
        expect(screen.getByRole("status").textContent).toContain("Latitude and longitude have been filled in");
    });
});
