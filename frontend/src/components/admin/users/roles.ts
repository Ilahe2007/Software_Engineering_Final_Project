export const roles = ["student", "teacher", "admin"] as const;
export type Role = (typeof roles)[number];

export type Account = {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
};

export function isRole(value: unknown): value is Role {
  return roles.some((role) => role === value);
}
