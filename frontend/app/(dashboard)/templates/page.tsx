"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";

interface Template {
  id: string;
  name: string;
  category: string;
  title_en: string;
  body_en: string;
  title_am: string;
  body_am: string;
}

export default function TemplatesPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [titleEn, setTitleEn] = useState("");
  const [bodyEn, setBodyEn] = useState("");
  const [titleAm, setTitleAm] = useState("");
  const [bodyAm, setBodyAm] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<Template | null>(null);

  const { data: templates } = useQuery({
    queryKey: ["templates"],
    queryFn: () => apiFetch<Template[]>("/api/v1/templates"),
  });

  const createTemplate = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/templates", {
        method: "POST",
        body: JSON.stringify({
          name,
          category: "announcement",
          title_en: titleEn,
          body_en: bodyEn,
          title_am: titleAm,
          body_am: bodyAm,
        }),
      }),
    onSuccess: () => {
      toast.success("Template saved.");
      setName("");
      setTitleEn("");
      setBodyEn("");
      setTitleAm("");
      setBodyAm("");
      qc.invalidateQueries({ queryKey: ["templates"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const deleteTemplate = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/templates/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Template deleted.");
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ["templates"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("templatesTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("templatesSubtitle")}</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("newTemplate")}</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2">
          <Input className="md:col-span-2" placeholder={t("tplNamePlaceholder")} value={name} onChange={(e) => setName(e.target.value)} />
          <Input placeholder={t("tplEnTitle")} value={titleEn} onChange={(e) => setTitleEn(e.target.value)} />
          <Input placeholder={t("tplAmTitle")} value={titleAm} onChange={(e) => setTitleAm(e.target.value)} />
          <Textarea placeholder={t("tplEnBody")} value={bodyEn} onChange={(e) => setBodyEn(e.target.value)} />
          <Textarea placeholder={t("tplAmBody")} value={bodyAm} onChange={(e) => setBodyAm(e.target.value)} />
          <div className="md:col-span-2">
            <Button onClick={() => createTemplate.mutate()} disabled={!name || !bodyEn || !bodyAm}>
              {t("saveTemplate")}
            </Button>
          </div>
        </CardContent>
      </Card>

      {!templates?.length ? (
        <EmptyState title={t("noTemplatesTitle")} description={t("noTemplatesDesc")} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {templates.map((tpl) => (
            <Card key={tpl.id}>
              <CardHeader className="flex-row items-center justify-between space-y-0">
                <CardTitle>{tpl.name}</CardTitle>
                <Button size="icon" variant="ghost" aria-label={t("delete")} onClick={() => setDeleteTarget(tpl)}>
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </CardHeader>
              <CardContent className="text-xs space-y-2">
                <div><strong>EN:</strong> {tpl.title_en} — {tpl.body_en}</div>
                <div><strong>AM:</strong> {tpl.title_am} — {tpl.body_am}</div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={!!deleteTarget}
        title={t("deleteTplTitle")}
        description={`${deleteTarget?.name}`}
        confirmLabel={t("delete")}
        destructive
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteTemplate.mutate(deleteTarget.id)}
      />
    </div>
  );
}
