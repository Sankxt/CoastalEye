import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import Login from "./Login";
import Register from "./Register";

describe("authentication pages", () => {
    it("renders login fields and toggles password visibility", async () => {
        render(<Login onLogin={vi.fn()} />);

        expect(screen.getByText("Secure Coastal Hazard Platform")).toBeTruthy();
        const password = screen.getByPlaceholderText("Enter your password");
        expect(password.getAttribute("type")).toBe("password");

        await userEvent.click(screen.getByRole("button", { name: "Show password" }));
        expect(password.getAttribute("type")).toBe("text");
    });

    it("validates matching passwords on registration", async () => {
        render(<Register onRegister={vi.fn()} />);

        await userEvent.type(screen.getByLabelText("Full name"), "Citizen Test");
        await userEvent.type(screen.getByLabelText("Email"), "citizen@example.org");
        await userEvent.type(screen.getByLabelText("Password"), "Citizen123!");
        await userEvent.type(screen.getByLabelText("Confirm password"), "Different123!");
        await userEvent.click(screen.getByRole("button", { name: "Create account" }));

        expect(screen.getByText("Password confirmation does not match.")).toBeTruthy();
    });
});
