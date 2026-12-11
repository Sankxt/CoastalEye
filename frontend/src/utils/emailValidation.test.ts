import { describe, expect, it } from "vitest";
import { validateEmailDomain } from "./emailValidation";

describe("validateEmailDomain", () => {
    it("rejects numbers anywhere in the domain", () => {
        expect(validateEmailDomain("person@123.com")).not.toBeNull();
        expect(validateEmailDomain("person@mail123.com")).not.toBeNull();
    });

    it("allows domains containing only letters", () => {
        expect(validateEmailDomain("person@mail.com")).toBeNull();
    });

    it("allows numbers in the email name before @", () => {
        expect(validateEmailDomain("person22@gmaill.com")).toBeNull();
    });
});
