export function useOrganization() {

  const organizationId =
    import.meta.env.VITE_DEV_ORGANIZATION_ID as
      | string
      | undefined;

  if (!organizationId) {
    throw new Error(
      "VITE_DEV_ORGANIZATION_ID is not configured."
    );
  }

  return {
    organizationId,
  };
}
