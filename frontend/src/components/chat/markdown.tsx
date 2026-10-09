import ReactMarkdown, { type Components } from "react-markdown"
import remarkGfm from "remark-gfm"

// Open links in a new tab, so following one doesn't leave the chat
const components: Components = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
    </a>
  ),
}

// Kept in its own module so the Markdown libraries load separately from the app
export default function Markdown({ children }: { children: string }) {
  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {children}
    </ReactMarkdown>
  )
}
