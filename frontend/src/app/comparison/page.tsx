import { redirect } from "next/navigation";

export default function ComparisonRedirectPage() {
  redirect("/testing?tab=comparison");
}
