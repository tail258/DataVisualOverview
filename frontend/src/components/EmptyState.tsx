import { Plus, Sparkle } from "@phosphor-icons/react";
import { HeroLens } from "./HeroLens";

interface EmptyStateProps {
  projectCount: number;
  onImport: () => void;
  onAiCreate: () => void;
}

export function EmptyState({ projectCount, onImport, onAiCreate }: EmptyStateProps) {
  const hasProjects = projectCount > 0;

  return (
    <main className="empty-state">
      <section className="welcome-stage" aria-labelledby="empty-title">
        <div className="welcome-stage__copy">
          <h1 id="empty-title" aria-label="让数据成为可调节的视觉实验">
            让数据成为
            <span>可调节的视觉实验</span>
          </h1>
          <p>
            描述数据与目标，审核生成的 Python 代码，再进入实时参数工作台。
          </p>
          <div className="welcome-stage__actions">
          <button className="button button--primary" type="button" onClick={onAiCreate}>
            <Sparkle size={17} weight="fill" />
            AI 创建可视化
          </button>
          <button className="button button--secondary" type="button" onClick={onImport}>
            <Plus size={17} weight="bold" />
            {hasProjects ? "导入新可视化" : "导入第一个可视化"}
          </button>
          </div>
          {hasProjects && (
            <p className="welcome-stage__return-note">
              也可以从左侧选择已有项目继续调参。
            </p>
          )}
        </div>
        <HeroLens />
      </section>
    </main>
  );
}
