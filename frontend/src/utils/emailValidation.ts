const DOMAIN_NUMBER = /[0-9]/;

export function validateEmailDomain(email: string): string | null {
    const atIndex = email.lastIndexOf("@");
    if (atIndex < 0) {
        return null;
    }

    const domain = email.slice(atIndex + 1);
    if (DOMAIN_NUMBER.test(domain)) {
        return "Email domain cannot contain numbers.";
    }

    return null;
}
