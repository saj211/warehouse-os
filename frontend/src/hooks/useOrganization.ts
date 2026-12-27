import { getSession } from "../auth";

export function useOrganization() {
  const organization = getSession()?.organizations[0];

  if (!organization) {
    throw new Error("Sign in first.");
  }

  return { organizationId: organization.id, organization };
}
