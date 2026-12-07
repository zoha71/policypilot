import { redirect } from "next/navigation";

export default function ImprovementsRedirectPage() {
  redirect("/testing?tab=improvements");
}
