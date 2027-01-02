import ReactMarkdown, {type Components} from 'react-markdown';
import remarkGfm from 'remark-gfm';

// react-markdown builds React elements itself and never inserts raw HTML, so text from the
// model cannot add script tags or event handlers. Images are dropped too (a remote picture
// would be loaded as soon as the reply appears), and unsafe link schemes such as javascript:
// are removed by its default URL filter.
//
// WHY remark-gfm: tables are a GFM extension, not plain markdown. Without it a table the model writes shows as one
// paragraph of pipe characters. It adds tables, strikethrough and task lists, and nothing that inserts raw HTML.
const components: Components = {
  a: ({href, children}) => (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  ),
};

export function Markdown({text}: {text: string}) {
  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components} disallowedElements={['img']} unwrapDisallowed>
      {text}
    </ReactMarkdown>
  );
}
