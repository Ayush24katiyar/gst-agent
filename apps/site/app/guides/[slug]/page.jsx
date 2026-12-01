import { notFound } from "next/navigation";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { getContent, listContent } from "@/lib/content";
import { articleJsonLd, breadcrumbJsonLd, buildMetadata } from "@/lib/seo";

export function generateStaticParams() {
  return listContent("guides").map((guide) => ({ slug: guide.slug }));
}

export async function generateMetadata({ params }) {
  const { slug } = await params;
  const guide = getContent("guides", slug);
  if (!guide) return {};
  return buildMetadata({
    title: guide.title,
    description: guide.summary,
    path: `/guides/${guide.slug}`,
    type: "article",
    published: guide.published,
    modified: guide.reviewed,
  });
}

export default async function GuidePage({ params }) {
  const { slug } = await params;
  const guide = getContent("guides", slug);
  if (!guide) notFound();

  const trail = [
    { name: "Home", path: "/" },
    { name: "Guides", path: "/guides" },
    { name: guide.title, path: `/guides/${guide.slug}` },
  ];

  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <JsonLd
        data={articleJsonLd({
          title: guide.title,
          description: guide.summary,
          path: `/guides/${guide.slug}`,
          published: guide.published,
          modified: guide.reviewed,
        })}
      />
      <Breadcrumbs items={trail} />

      <article className="prose">
        <h1>{guide.title}</h1>
        <p className="muted">Last reviewed: {guide.reviewed}</p>
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{guide.body}</ReactMarkdown>
        <p className="muted">
          This guide is general information, not advice. A CA must apply it to the facts of a
          specific client. Sources are listed above and in each section where relevant.
        </p>
        <p>
          <Link href="/guides">All GST guides</Link>
        </p>
      </article>
    </div>
  );
}
