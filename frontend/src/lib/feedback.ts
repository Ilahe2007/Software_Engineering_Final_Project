export const passwordGuide =
  "Use 10–128 characters. Avoid common passwords and your email address.";

export type Feedback = {
  errors?: Record<string, string>;
  error?: string;
  success?: string;
  destination?: string;
};

export function fieldProps(name: string, error?: string, hint?: string) {
  return {
    "aria-invalid": error ? true : undefined,
    "aria-describedby":
      [hint, error && name + "-error"].filter(Boolean).join(" ") || undefined,
  };
}

export function fieldMessage(name: string, reason: string) {
  const label = (name[0].toUpperCase() + name.slice(1)).replaceAll("_", " ");
  if (reason === "must be a non-empty string" || reason === "is required")
    return label + " is required.";
  if (/^(must|is|has)\b/.test(reason)) return label + " " + reason + ".";
  return reason.charAt(0).toUpperCase() + reason.slice(1);
}

export async function failure(
  response: Response,
  fields: string[],
  fallback: string,
): Promise<Feedback> {
  const data = await response.json().catch(() => null);
  const errors: Record<string, string> = {};
  if (response.status === 400) {
    for (const field of fields) {
      const reason = data?.details?.[field];
      if (typeof reason === "string" && reason)
        errors[field] = fieldMessage(field, reason);
    }
    if (Object.keys(errors).length) return { errors };
  }
  return {
    error:
      response.status < 500 && typeof data?.message === "string"
        ? data.message
        : fallback,
  };
}
