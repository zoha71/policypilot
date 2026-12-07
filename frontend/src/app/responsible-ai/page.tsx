import { redirect } from "next/navigation";

export default function ResponsibleAIRedirectPage() {
  redirect("/testing?tab=responsible");
}
