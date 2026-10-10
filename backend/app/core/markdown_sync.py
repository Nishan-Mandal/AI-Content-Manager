import re
import unicodedata
from typing import List, Dict, Any, Optional

class MarkdownSyncEngine:
    """
    Utilities for syncing Markdown with clean HTML, calculating reading times,
    generating SEO slugs, and building Schema.org JSON-LD structures.
    """

    @staticmethod
    def calculate_reading_time(text: str, words_per_minute: int = 220) -> int:
        """Estimates reading time in minutes based on word count."""
        words = len(re.findall(r"\w+", text))
        minutes = max(1, round(words / words_per_minute))
        return minutes

    @staticmethod
    def generate_slug(text: str) -> str:
        """Converts text/title to a clean URL slug."""
        text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
        text = re.sub(r'[^\w\s-]', '', text).strip().lower()
        return re.sub(r'[-\s]+', '-', text)

    @staticmethod
    def markdown_to_html(markdown_text: str) -> str:
        """
        Simple, clean converter transforming Markdown headers, lists, code, tables,
        and bold/italic elements into semantic HTML5.
        """
        html = markdown_text

        # Code blocks ```language ... ```
        html = re.sub(
            r'```(\w+)?\n([\s\S]*?)```',
            r'<pre><code class="language-\1">\2</code></pre>',
            html
        )

        # Inline code `code`
        html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)

        # Headings
        html = re.sub(r'^### (.*$)', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.*$)', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.*$)', r'<h1>\1</h1>', html, flags=re.MULTILINE)

        # Images ![alt](url)
        html = re.sub(r'!\[(.*?)\]\((.*?)\)', r'<img src="\2" alt="\1" class="blog-image" />', html)

        # Links [text](url)
        html = re.sub(r'\[(.*?)\]\((.*?)\)', r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', html)

        # Bold & Italic
        html = re.sub(r'\*\*\*(.*?)\*\*\*', r'<strong><em>\1</em></strong>', html)
        html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.*?)\*', r'<em>\1</em>', html)

        # Blockquotes > text
        html = re.sub(r'^> (.*$)', r'<blockquote><p>\1</p></blockquote>', html, flags=re.MULTILINE)

        # Unordered Lists - item
        html = re.sub(r'^\s*[-*]\s+(.*$)', r'<li>\1</li>', html, flags=re.MULTILINE)
        html = re.sub(r'(<li>.*?</li>)+', r'<ul>\g<0></ul>', html, flags=re.DOTALL)

        # Paragraphs (lines separated by double newlines)
        paragraphs = html.split('\n\n')
        wrapped_paragraphs = []
        for p in paragraphs:
            p = p.strip()
            if not p:
                continue
            if p.startswith(('<h1', '<h2', '<h3', '<pre', '<blockquote', '<ul', '<table', '<img')):
                wrapped_paragraphs.append(p)
            else:
                wrapped_paragraphs.append(f'<p>{p}</p>')

        return '\n'.join(wrapped_paragraphs)

    @staticmethod
    def build_schema_json_ld(
        title: str,
        description: str,
        hero_image_url: Optional[str] = None,
        faqs: Optional[List[Dict[str, str]]] = None,
        author_name: str = "Industry Research Team",
        url: Optional[str] = None,
        published_at: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generates standard Schema.org JSON-LD for Article and FAQPage."""
        schema: Dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": title,
            "description": description,
            "author": {
                "@type": "Person",
                "name": author_name
            }
        }
        
        if url:
            schema["url"] = url
        if published_at:
            schema["datePublished"] = published_at
        if hero_image_url:
            schema["image"] = [hero_image_url]

        if faqs and len(faqs) > 0:
            schema["mainEntity"] = {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": faq.get("question", ""),
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": faq.get("answer", "")
                        }
                    }
                    for faq in faqs if "question" in faq and "answer" in faq
                ]
            }

        return schema

    render_html = markdown_to_html
    generate_schema_json_ld = build_schema_json_ld

markdown_sync = MarkdownSyncEngine()
