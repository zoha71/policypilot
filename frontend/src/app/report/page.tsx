import { redirect } from "next/navigation";

export default function ReportRedirectPage() {
  redirect("/testing?tab=report");
}
