export interface Session {
  token: string;
  user: { email: string; full_name: string };
  organizations: { id: string; name: string; role: string }[];
}

const KEY = "warehouseos-session";

export function getSession(): Session | null {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "null");
  } catch {
    return null;
  }
}

export function saveSession(session: Session) {
  localStorage.setItem(KEY, JSON.stringify(session));
}

export function signOut() {
  localStorage.removeItem(KEY);
  window.location.assign("/");
}
