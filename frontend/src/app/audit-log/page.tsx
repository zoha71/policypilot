import { redirect } from "next/navigation";

export default function AuditLogRedirectPage() {
  redirect("/reviews?tab=history");
}
