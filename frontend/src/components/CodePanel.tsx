import { Check, Copy, X } from "@phosphor-icons/react";
import { useState } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";

interface CodePanelProps {
  code: string;
  onClose: () => void;
}

export default function CodePanel({ code, onClose }: CodePanelProps) {
  const [isCopied, setIsCopied] = useState(false);

  async function copyCode() {
    await navigator.clipboard.writeText(code);
    setIsCopied(true);
    window.setTimeout(() => setIsCopied(false), 1600);
  }

  return (
    <aside className="code-panel" aria-label="Python 代码">
      <header className="code-panel__header">
        <div>
          <span className="code-panel__dot" aria-hidden="true" />
          <span>visualization.py</span>
        </div>
        <div className="code-panel__actions">
          <button
            className="icon-button icon-button--code"
            type="button"
            onClick={copyCode}
            aria-label="复制代码"
            title="复制代码"
          >
            {isCopied ? <Check size={17} /> : <Copy size={17} />}
          </button>
          <button
            className="icon-button icon-button--code"
            type="button"
            onClick={onClose}
            aria-label="关闭代码面板"
            title="关闭代码面板"
          >
            <X size={18} />
          </button>
        </div>
      </header>
      <div className="code-panel__body">
        <SyntaxHighlighter
          language="python"
          style={vscDarkPlus}
          showLineNumbers
          wrapLongLines
          customStyle={{
            margin: 0,
            minHeight: "100%",
            background: "transparent",
            fontFamily:
              '"Cascadia Code", "JetBrains Mono", "SFMono-Regular", Consolas, monospace',
            fontSize: "13px",
            lineHeight: 1.65,
            padding: "16px 12px 32px",
          }}
          lineNumberStyle={{
            minWidth: "36px",
            paddingRight: "16px",
            color: "var(--text-tertiary)",
          }}
        >
          {code}
        </SyntaxHighlighter>
      </div>
    </aside>
  );
}

