import ReactMarkdown, {type Components} from 'react-markdown';

// react-markdown builds React elements itself and never inserts raw HTML, so text from the
// model cannot add script tags or event handlers. Images are dropped too (a remote picture
// would be loaded as soon as the reply appears), and unsafe link schemes such as javascript:
// are removed by its default URL filter.
const components: Components = {
  a: ({href, children}) => (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  ),
};

export function Markdown({text}: {text: string}) {
  return (
    <ReactMarkdown components={components} disallowedElements={['img']} unwrapDisallowed>
      {text}
    </ReactMarkdown>
  );
}
