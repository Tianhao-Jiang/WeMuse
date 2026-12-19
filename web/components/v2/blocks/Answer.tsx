"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { AskBlock, AskResponse, ItemView, TopicCard } from "@/lib/kb-types";
import { axisLabel, CATEGORY_LABEL, formatCount, formatDate, sceneLabel, subLabel } from "@/lib/kb-labels";
import { hrefFor, slugOf } from "@/lib/kb-api";
import { ColorPoster, RatioBar } from "../ColorPoster";
import { GradeBadge } from "../Evidence";
import { Cite, Tag } from "../Bits";
import { BrandRow, TierPips } from "../BrandBits";
import { ItemRows } from "./ItemRows";
import { DupeTabs } from "./Dupes";
import { Citations, citationIndex } from "./Citations";

type B<T extends AskBlock["type"]> = Extract<AskBlock, { type: T }>;

const ROLE_LABEL: Record<string, string> = {
  subject: "人物",
  requested_event: "你问的场次",
  parent_event: "所属活动",
  brand: "品牌",
  group: "组合",
  topic: "话题",
};

function EntityCard({ b, index, scope }: { b: B<"entity_card">; index: Record<string, number>; scope: string }) {
  if (!b.entities.length) return null;
  const subject = b.entities.find((e) => e.role === "subject" || e.role === "brand" || e.role === "topic") ?? b.entities[0];
  const rest = b.entities.filter((e) => e !== subject);
  return (
    <section className="bg-night px-5 pb-5 pt-4 text-white">
      <p className="meta text-white/60">{ROLE_LABEL[subject.role] ?? "实体"} · 已对齐</p>
      <Link href={hrefFor(subject.entity.id)} className="brandmark mt-2 block text-[34px] leading-[0.95] hover:text-white/80">
        {subject.entity.label}
      </Link>
      {subject.aliases.length > 0 && <p className="mt-1.5 text-[12.5px] text-white/70">{subject.aliases.slice(0, 4).join(" / ")}</p>}
      {rest.length > 0 && (
        <dl className="mt-4 space-y-2 border-t border-night-line pt-3">
          {rest.map((e) => (
            <div key={e.entity.id} className="grid grid-cols-[72px_1fr] gap-2">
              <dt className="meta pt-[2px] text-white/50">{ROLE_LABEL[e.role] ?? e.role}</dt>
              <dd className="min-w-0 text-[13px]">
                <Link href={hrefFor(e.entity.id)} className="font-semibold hover:underline">
                  {e.entity.label}
                </Link>
                {(e.date_start || e.venue || e.city) && (
                  <span className="mt-0.5 block font-mono text-[11px] text-white/65">
                    {[formatDate(e.date_start, e.date_end), e.city, e.venue].filter(Boolean).join(" · ")}
                  </span>
                )}
                <Cite ids={e.citation_ids} index={index} scope={scope} onDark />
              </dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}

function StatusNote({ b, onAsk }: { b: B<"status_note">; onAsk?: (q: string) => void }) {
  const tone = b.code === "no_exact_evidence" || b.code === "no_results" ? "border-amber" : "border-accent";
  const label =
    b.code === "no_exact_evidence"
      ? "情报状态 · 这场暂无可核实品牌"
      : b.code === "partial_evidence"
        ? "情报状态 · 部分已核实"
        : b.code === "ambiguous"
          ? "需要你选一下"
          : b.code === "image_confirmation"
            ? "识图 · 待你确认"
            : "库里还没有";
  return (
    <section className={`mx-5 border-l-2 ${tone} bg-card px-4 py-3`}>
      <p className={`meta ${b.code === "no_exact_evidence" || b.code === "no_results" ? "text-amber" : "text-accent"}`}>{label}</p>
      <p className="mt-1.5 text-[13.5px] leading-relaxed">{b.message}</p>
      {b.candidates.length > 0 && (
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {b.candidates.map((c) => (
            <button key={c.id} onClick={() => onAsk?.(c.label)} className="rounded-[2px] border border-ink px-2.5 py-1 text-[12px] font-medium hover:bg-ink hover:text-white">
              {c.label}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

function Summary({ b, index, scope }: { b: B<"summary">; index: Record<string, number>; scope: string }) {
  return (
    <section className="px-5">
      <p className="text-[15.5px] font-medium leading-[1.65]">
        {b.text}
        <Cite ids={b.citation_ids} index={index} scope={scope} />
      </p>
      {b.generated_by === "llm" && <p className="meta mt-1.5 text-mute">AI 导语 · 事实由知识库渲染</p>}
    </section>
  );
}

function LookBreakdown({
  b,
  index,
  scope,
  selected,
  onSelect,
}: {
  b: B<"look_breakdown">;
  index: Record<string, number>;
  scope: string;
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const L = b.look;
  return (
    <section>
      <div className="flex items-baseline justify-between px-5">
        <p className={`meta ${b.match === "related" ? "text-accent" : "text-mute"}`}>
          {b.match === "related" ? "最相关的有来源造型 · 另一场活动" : "这场的造型拆解"}
        </p>
        <Link href={`/outfits/${encodeURIComponent(slugOf(L.id))}`} className="hit meta relative text-ink underline underline-offset-4 hover:text-accent">
          造型页 →
        </Link>
      </div>
      <div className="mt-2 px-5">
        <ColorPoster
          swatches={L.swatches}
          headline={L.person_label}
          kicker={[formatDate(L.date), L.event_label].filter(Boolean).join(" · ")}
          meta={L.brands.map((x) => x.label).join(" · ") || "品牌待证实"}
          badge={<GradeBadge grade={L.verification} onDark />}
          size="md"
          className="aspect-[16/10]"
        />
        <RatioBar swatches={L.swatches} className="mt-2" />
        <p className="mt-3 text-[16px] font-bold leading-snug">
          {L.title}
          <Cite ids={L.citation_ids} index={index} scope={scope} />
        </p>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {L.scene && <Tag tone="soft">{sceneLabel(L.scene)}</Tag>}
          {L.style_tags.slice(0, 3).map((t) => (
            <Tag key={t}>{axisLabel(t)}</Tag>
          ))}
        </div>
      </div>
      <div className="mt-4">
        <ItemRows items={b.items} index={index} scope={scope} selected={selected} onSelect={onSelect} />
      </div>
      {(b.styling_notes.length > 0 || b.metrics.length > 0) && (
        <div className="space-y-1.5 px-5 pt-3 text-[12.5px] text-graphite">
          {b.styling_notes.map((n) => (
            <p key={n.key}>
              <span className="meta mr-2 text-mute">{n.kind === "accessory_observed" ? "配饰" : n.kind === "hair" ? "发型" : "造型"}</span>
              {n.text}
              <Cite ids={n.citation_ids} index={index} scope={scope} />
            </p>
          ))}
          {b.metrics.map((m) => (
            <p key={m.key}>
              <span className="meta mr-2 text-mute">{m.kind === "fancam_views" ? "直拍播放" : m.kind}</span>
              <span className="font-mono tnum">
                {m.approximate ? "约 " : ""}
                {formatCount(m.value)}
              </span>
              <span className="text-mute"> · 截至 {formatDate(m.observed_on)}</span>
              <Cite ids={m.citation_ids} index={index} scope={scope} />
            </p>
          ))}
        </div>
      )}
    </section>
  );
}

function BrandProfile({ b, index, scope }: { b: B<"brand_profile">; index: Record<string, number>; scope: string }) {
  return (
    <section>
      <div className="px-5">
        <p className="meta text-mute">BRAND · 品牌档案 · 编辑分析</p>
        <Link href={`/brands/${encodeURIComponent(slugOf(b.brand.id))}`} className="brandmark mt-1 block text-[28px] hover:text-accent">
          {b.brand.name}
        </Link>
        <div className="mt-1.5 flex items-center gap-3 text-[12.5px] text-graphite">
          <TierPips tier={b.brand.tier} />
          <span>{b.brand.top_style_tags.slice(0, 3).map(axisLabel).join(" / ")}</span>
        </div>
        {b.brand.scene_tags.length > 0 && (
          <div className="mt-2.5 flex flex-wrap items-center gap-1">
            <span className="meta mr-1 text-mute">适合场景</span>
            {b.brand.scene_tags.map((s) => (
              <Tag key={s} tone="soft">{sceneLabel(s)}</Tag>
            ))}
          </div>
        )}
        {b.blurb && (
          <p className="mt-3 text-[14px] leading-relaxed">
            {b.blurb}
            <Cite ids={b.citation_ids} index={index} scope={scope} />
          </p>
        )}
      </div>
      {b.peers.length > 0 && (
        <div className="mt-4">
          <p className="meta px-5 text-mute">同档相近 · PEERS</p>
          <div className="mt-1 border-t border-hair">
            {b.peers.slice(0, 4).map((m) => (
              <BrandRow key={m.brand.id} brand={m.brand} />
            ))}
          </div>
        </div>
      )}
      {b.dupe_brands.length > 0 && (
        <div className="mt-4">
          <p className="meta px-5 text-accent">更平价的替代 · DUPES</p>
          <div className="mt-1 border-t border-hair">
            {b.dupe_brands.slice(0, 4).map((m) => (
              <BrandRow key={m.brand.id} brand={m.brand} />
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

function extraTraits(label: string, ...traits: (string | null)[]) {
  return traits.filter((t): t is string => !!t && !label.includes(t)).join(" · ");
}

// Recommendations have no source by definition, so they get the amber "unverified" treatment, never the accent.
function Recommendation({ b }: { b: B<"recommendation"> }) {
  return (
    <section className="mx-5 border-l-2 border-amber bg-card px-4 py-4">
      <div className="flex items-center justify-between gap-3">
        <p className="meta text-amber">推荐 · 未核实</p>
        <p className="meta text-mute">{b.generated_by === "llm" ? "模型生成" : "规则生成"}</p>
      </div>
      <h3 className="cn-title mt-1.5 text-[18px]">{b.title}</h3>
      {b.text && <p className="mt-2 text-[14px] leading-relaxed">{b.text}</p>}
      {b.items.length > 0 && (
        <ul className="mt-3 border-t border-hair">
          {b.items.map((it) => (
            <li key={it.key} className="flex items-baseline gap-3 border-b border-hair py-2.5 text-[13.5px]">
              <span className="meta w-10 shrink-0 text-mute">{CATEGORY_LABEL[it.category] ?? it.category}</span>
              <span className="min-w-0 flex-1">
                {it.label}
                {extraTraits(it.label, it.color, it.material) && (
                  <span className="ml-1.5 text-[12px] text-mute">{extraTraits(it.label, it.color, it.material)}</span>
                )}
              </span>
            </li>
          ))}
        </ul>
      )}
      {b.brands.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="meta mr-1 text-mute">可以看</span>
          {b.brands.map((br) => (
            <Link
              key={br.id}
              href={`/brands/${encodeURIComponent(slugOf(br.id))}`}
              className="hit relative inline-flex h-8 items-center rounded-[2px] border border-hair px-2 text-[12.5px] font-semibold uppercase tracking-tight hover:border-ink"
            >
              {br.label}
            </Link>
          ))}
        </div>
      )}
      <p className="mt-3 text-[11.5px] leading-relaxed text-mute">{b.note}</p>
    </section>
  );
}

const LIST_BASIS = { style: "按风格", budget: "按预算", scene: "按场景" } as const;

function BrandList({ b, index, scope }: { b: B<"brand_list">; index: Record<string, number>; scope: string }) {
  return (
    <section>
      <div className="px-5">
        <p className="meta text-mute">BRANDS · {LIST_BASIS[b.basis]} · 编辑分析</p>
        <h3 className="cn-title mt-1 text-[18px]">{b.title}</h3>
      </div>
      <div className="mt-2 border-t border-hair">
        {b.brands.map((m) => (
          <BrandRow
            key={m.brand.id}
            brand={m.brand}
            note={
              b.basis === "scene" && b.scene
                ? [b.scene, ...m.brand.scene_tags.filter((s) => s !== b.scene)].slice(0, 4).map(sceneLabel).join(" / ")
                : b.basis === "style" && b.style
                  ? [b.style, ...m.brand.top_style_tags.filter((s) => s !== b.style)].slice(0, 3).map(axisLabel).join(" / ")
                  : undefined
            }
          />
        ))}
      </div>
      <p className="mt-2 px-5 text-[11.5px] leading-relaxed text-mute">
        {b.note}
        <Cite ids={b.citation_ids} index={index} scope={scope} />
      </p>
    </section>
  );
}

export function TopicTile({ t, compact = false }: { t: TopicCard; compact?: boolean }) {
  return (
    <Link href={`/topics/${encodeURIComponent(slugOf(t.id))}`} className="block rounded-[2px] border border-hair bg-card p-4 hover:border-ink">
      <div className="flex items-center justify-between">
        <p className="meta text-accent">{t.season ?? "TREND"} · {t.topic_kind === "item" ? "单品" : t.topic_kind === "color" ? "色彩" : t.topic_kind === "material" ? "材质" : "风格"}</p>
        {t.signals[0] && (
          <p className="meta text-mute">
            {t.signals[0].platform} {formatCount(t.signals[0].value)} · {t.signals[0].observed_on.slice(0, 7).replace("-", ".")}
          </p>
        )}
      </div>
      <p className="cn-title mt-2 text-[20px]">{t.name}</p>
      {!compact && <p className="mt-1.5 line-clamp-3 text-[12.5px] leading-relaxed text-graphite">{t.summary}</p>}
      {t.related_brands.length > 0 && (
        <p className="mt-2 truncate text-[11.5px] font-semibold uppercase tracking-tight">{t.related_brands.slice(0, 4).map((x) => x.label).join(" · ")}</p>
      )}
    </Link>
  );
}

function TopicBlock({ b, index, scope }: { b: B<"topic">; index: Record<string, number>; scope: string }) {
  return (
    <section className="px-5">
      <TopicTile t={b.topic} />
      {b.topic.signals.length > 0 && (
        <ul className="mt-2 space-y-1 text-[12px] text-graphite">
          {b.topic.signals.map((s) => (
            <li key={s.key}>
              <span className="meta mr-2 text-mute">信号</span>
              {s.platform} {s.kind === "platform_note_count" ? "相关笔记" : s.kind === "media_mentions" ? "媒体提及" : "指数"}{" "}
              <span className="font-mono tnum">{s.approximate ? "约 " : ""}{formatCount(s.value)}</span>
              <span className="text-mute"> · {formatDate(s.observed_on)}</span>
              <Cite ids={s.citation_ids} index={index} scope={scope} />
            </li>
          ))}
        </ul>
      )}
      {b.key_items.length > 0 && (
        <div className="mt-4">
          <p className="meta text-mute">关键单品</p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {b.key_items.map((k) => (
              <Tag key={k.key}>{k.label || subLabel(k.category, k.subcategory)}</Tag>
            ))}
          </div>
        </div>
      )}
      {b.how_to.length > 0 && (
        <ol className="mt-4 space-y-2">
          {b.how_to.map((h, i) => (
            <li key={h.key} className="grid grid-cols-[22px_1fr] text-[13.5px] leading-relaxed">
              <span className="meta pt-[3px] text-accent">{String(i + 1).padStart(2, "0")}</span>
              <span>{h.text}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

const ACTION: Record<string, { label: string; cls: string }> = {
  keep: { label: "保留", cls: "bg-ink text-white" },
  replace: { label: "换成", cls: "bg-accent text-white" },
  omit: { label: "去掉", cls: "border border-ink text-ink" },
  add: { label: "加上", cls: "border border-accent text-accent" },
};

const WEAR_TITLE: Record<string, string> = {
  airport: "机舱和步行都舒服的穿法",
  commute: "降到日常通勤的版本",
  concert: "看演出：好看，也站得久",
  date: "约会：近看也经得起的细节",
  weekend: "周末 Citywalk 的轻松版本",
  party: "派对：保留一个记忆点就够",
  interview: "正式场合的克制版本",
};

function WearIt({ b, index, scope, fromStage }: { b: B<"wear_it">; index: Record<string, number>; scope: string; fromStage: boolean }) {
  const title = fromStage ? "把舞台感降一档，明天就能穿出门" : WEAR_TITLE[b.scene] ?? `穿到${sceneLabel(b.scene) || "日常"}`;
  return (
    <section className="px-5">
      <p className="meta text-mute">WEAR IT · 穿到{sceneLabel(b.scene) || "日常"}</p>
      <h3 className="cn-title mt-1 text-[18px]">{title}</h3>
      <ol className="mt-3 space-y-2.5">
        {b.steps.map((s, i) => (
          <li key={`${s.rule_id}-${i}`} className="grid grid-cols-[44px_1fr] items-start gap-2">
            <span className={`flex h-6 items-center justify-center rounded-[2px] text-[11.5px] font-semibold ${ACTION[s.action]?.cls ?? "bg-paper-2"}`}>
              {ACTION[s.action]?.label ?? s.action}
            </span>
            <span className="text-[13.5px] leading-relaxed">{s.text}</span>
          </li>
        ))}
      </ol>
      <p className="meta mt-3 text-mute">
        {b.check_status === "compatible" ? "整套检查通过" : b.check_status === "conditional_tension" ? "有条件张力，见上" : b.check_status === "hard_conflict" ? "存在冲突" : "穿法建议 · 规则库"}
        {b.generated_by === "llm" && " · AI 改写"}
        <Cite ids={b.citation_ids} index={index} scope={scope} />
      </p>
    </section>
  );
}

function FollowUps({ b, onAsk }: { b: B<"follow_ups">; onAsk?: (q: string) => void }) {
  if (!b.suggestions.length) return null;
  return (
    <section className="px-5">
      <p className="meta text-mute">接着问</p>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {b.suggestions.map((s) => (
          <button
            key={s.query}
            onClick={() => onAsk?.(s.query)}
            className="flex min-h-10 items-center rounded-[2px] border border-ink bg-card px-3.5 text-[12.5px] font-medium hover:bg-ink hover:text-white"
          >
            {s.label}
          </button>
        ))}
      </div>
    </section>
  );
}

/** Renders one /api/ask response. `scope` keeps citation anchors unique when several turns are on screen. */
export function AnswerView({ res, scope, onAsk }: { res: AskResponse; scope: string; onAsk?: (q: string) => void }) {
  const cites = useMemo(() => res.blocks.find((b): b is B<"citations"> => b.type === "citations")?.items ?? [], [res]);
  const index = useMemo(() => citationIndex(cites), [cites]);
  const items = useMemo(() => {
    const m = new Map<string, ItemView>();
    res.blocks.forEach((b) => b.type === "look_breakdown" && b.items.forEach((it) => m.set(it.id, it)));
    return m;
  }, [res]);
  const dupeItems = res.blocks.filter((b): b is B<"dupes"> => b.type === "dupes");
  const lookScene = useMemo(() => {
    const m = new Map<string, string>();
    res.blocks.forEach((b) => b.type === "look_breakdown" && m.set(b.look.id, b.look.scene));
    return m;
  }, [res]);
  const statusText = new Set(res.blocks.flatMap((b) => (b.type === "status_note" ? [b.message.trim()] : [])));
  const [selected, setSelected] = useState<string | null>(dupeItems[0]?.item_id ?? null);

  return (
    <div className="space-y-7 pb-4">
      {res.blocks.map((b, i) => {
        const key = `${b.type}-${i}`;
        switch (b.type) {
          case "entity_card":
            return <EntityCard key={key} b={b} index={index} scope={scope} />;
          case "status_note":
            return <StatusNote key={key} b={b} onAsk={onAsk} />;
          case "summary":
            // Don't print the same sentence twice when the status note already says it.
            return statusText.has(b.text.trim()) ? null : <Summary key={key} b={b} index={index} scope={scope} />;
          case "recommendation":
            return <Recommendation key={key} b={b} />;
          case "look_breakdown":
            return <LookBreakdown key={key} b={b} index={index} scope={scope} selected={selected} onSelect={setSelected} />;
          case "brand_profile":
            return <BrandProfile key={key} b={b} index={index} scope={scope} />;
          case "topic":
            return <TopicBlock key={key} b={b} index={index} scope={scope} />;
          case "brand_list":
            return b.brands.length ? <BrandList key={key} b={b} index={index} scope={scope} /> : null;
          case "dupes": {
            // When several item dupes exist, show only the selected item's; the item list acts as the switch.
            if (dupeItems.length > 1 && b.item_id && b.item_id !== selected) return null;
            const it = b.item_id ? items.get(b.item_id) : undefined;
            const name = it ? subLabel(it.category, it.subcategory) : b.target ? subLabel(b.target.category, b.target.subcategory) || CATEGORY_LABEL[b.target.category] : "";
            return (
              <section key={key}>
                <p className="meta px-5 text-mute">DUPES · 分档平替</p>
                <h3 className="cn-title mt-1 px-5 text-[18px]">
                  {[b.target?.color, name].filter(Boolean).join(" ")}
                  {dupeItems.length > 1 && <span className="ml-2 text-[12px] font-medium text-mute">点上面的单品切换</span>}
                </h3>
                <div className="mt-2">
                  <DupeTabs options={b.alternatives} index={index} scope={scope} />
                </div>
              </section>
            );
          }
          case "wear_it":
            return (
              <WearIt
                key={key}
                b={b}
                index={index}
                scope={scope}
                fromStage={["stage", "runway", "party"].includes((b.look_id && lookScene.get(b.look_id)) || "")}
              />
            );
          case "trend_context":
            return b.cards.length ? (
              <section key={key} className="space-y-2 px-5">
                <p className="meta text-mute">相关潮流话题</p>
                {b.cards.map((t) => (
                  <TopicTile key={t.id} t={t} compact />
                ))}
              </section>
            ) : null;
          case "follow_ups":
            return <FollowUps key={key} b={b} onAsk={onAsk} />;
          case "citations":
            return <Citations key={key} items={b.items} scope={scope} asOf={res.as_of} />;
          default:
            return null;
        }
      })}
    </div>
  );
}
