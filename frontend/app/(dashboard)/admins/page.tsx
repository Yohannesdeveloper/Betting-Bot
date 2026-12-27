"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";

interface AdminProfile {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export default function AdminsPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("editor");

  const { data: admins } = useQuery({
    queryKey: ["admins"],
    queryFn: () => apiFetch<AdminProfile[]>("/api/v1/admins"),
  });

  const inviteAdmin = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/admins", {
        method: "POST",
        body: JSON.stringify({ email, full_name: fullName, role }),
      }),
    onSuccess: () => {
      toast.success("Admin invited.");
      setEmail("");
      setFullName("");
      qc.invalidateQueries({ queryKey: ["admins"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("adminsTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("adminsSubtitle")}</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("inviteAdmin")}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Input className="flex-1 min-w-[200px]" placeholder={t("emailLabel")} value={email} onChange={(e) => setEmail(e.target.value)} />
          <Input className="flex-1 min-w-[160px]" placeholder={t("fullNamePlaceholder")} value={fullName} onChange={(e) => setFullName(e.target.value)} />
          <select className="h-9 rounded-md border border-border bg-card px-3 text-sm" value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="viewer">Viewer</option>
            <option value="editor">Editor</option>
            <option value="admin">Admin</option>
            <option value="super_admin">Super Admin</option>
          </select>
          <Button onClick={() => inviteAdmin.mutate()} disabled={!email}>{t("inviteBtn")}</Button>
        </CardContent>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-border bg-muted/50 text-left text-xs uppercase text-muted-foreground">
              <tr>
                <th className="p-3">{t("emailLabel")}</th>
                <th className="p-3">{t("fullNamePlaceholder")}</th>
                <th className="p-3">{t("thRole")}</th>
                <th className="p-3">{t("thStatus")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {admins?.map((a) => (
                <tr key={a.id}>
                  <td className="p-3">{a.email}</td>
                  <td className="p-3">{a.full_name || "—"}</td>
                  <td className="p-3"><Badge>{a.role}</Badge></td>
                  <td className="p-3"><Badge variant={a.is_active ? "success" : "destructive"}>{a.is_active ? t("active") : t("inactive")}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
