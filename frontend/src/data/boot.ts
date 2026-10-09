import { GUEST, type DocTypeName } from "../constants";

export const boot = {
  get user(): string | undefined {
    return window.user;
  },
  get fullName(): string {
    return window.full_name ?? window.user ?? "";
  },
};

export function isLoaded(): boolean {
  return Boolean(window.user);
}

export function isGuest(): boolean {
  return window.user === GUEST;
}

export function canRead(doctype: DocTypeName): boolean {
  return window.can_read?.includes(doctype) ?? false;
}

export function canCreate(doctype: DocTypeName): boolean {
  return window.can_create?.includes(doctype) ?? false;
}
