import {
  ChartLineUp,
  CaretLeft,
  DotsThree,
  PencilSimple,
  Plus,
  Sparkle,
  PushPin,
  PushPinSlash,
  SidebarSimple,
  Trash,
  X,
} from "@phosphor-icons/react";
import { useEffect, useRef, useState } from "react";
import { formatProjectNumber } from "../projectDisplay";
import type { Project } from "../types";

interface AppSidebarProps {
  projects: Project[];
  activeProjectId: string | null;
  isCollapsed: boolean;
  isMobileOpen: boolean;
  onSelect: (projectId: string) => void;
  onImport: () => void;
  onAiCreate: () => void;
  onCollapse: () => void;
  onMobileClose: () => void;
  onRename: (project: Project) => void;
  onTogglePin: (project: Project) => void;
  onDelete: (project: Project) => void;
}

export function AppSidebar({
  projects,
  activeProjectId,
  isCollapsed,
  isMobileOpen,
  onSelect,
  onImport,
  onAiCreate,
  onCollapse,
  onMobileClose,
  onRename,
  onTogglePin,
  onDelete,
}: AppSidebarProps) {
  const [openMenuId, setOpenMenuId] = useState<string | null>(null);
  const sidebarRef = useRef<HTMLElement>(null);

  useEffect(() => {
    function closeMenu(event: MouseEvent) {
      if (!sidebarRef.current?.contains(event.target as Node)) {
        setOpenMenuId(null);
      }
    }
    document.addEventListener("mousedown", closeMenu);
    return () => document.removeEventListener("mousedown", closeMenu);
  }, []);

  return (
    <>
      {isMobileOpen && (
        <button
          className="sidebar-backdrop"
          type="button"
          aria-label="关闭项目栏背景"
          onClick={onMobileClose}
        />
      )}
      <aside
        ref={sidebarRef}
        className={[
          "sidebar",
          isCollapsed ? "sidebar--collapsed" : "",
          isMobileOpen ? "sidebar--mobile-open" : "",
        ]
          .filter(Boolean)
          .join(" ")}
        aria-label="可视化项目"
      >
        <div className="sidebar__header">
          <div className="brand">
            <span className="brand__mark" aria-hidden="true">
              <ChartLineUp size={20} weight="duotone" />
            </span>
            {!isCollapsed && <span className="brand__name">AI 可视化实验台</span>}
          </div>
          <button
            className="icon-button icon-button--inverse sidebar__mobile-close"
            type="button"
            onClick={onMobileClose}
            aria-label="关闭项目栏"
            title="关闭项目栏"
          >
            <X size={18} />
          </button>
          <button
            className="icon-button icon-button--inverse sidebar__collapse"
            type="button"
            onClick={onCollapse}
            aria-label={isCollapsed ? "展开项目栏" : "收起项目栏"}
            title={isCollapsed ? "展开项目栏" : "收起项目栏"}
          >
            {isCollapsed ? <SidebarSimple size={19} /> : <CaretLeft size={19} />}
          </button>
        </div>

        <button
          className={[
            "sidebar__new",
            "sidebar__new--ai",
            isCollapsed ? "sidebar__new--collapsed" : "",
          ].join(" ")}
          type="button"
          onClick={onAiCreate}
          aria-label="AI 创建可视化"
          title="AI 创建可视化"
        >
          <Sparkle size={17} weight="fill" />
          {!isCollapsed && <span>AI 创建可视化</span>}
        </button>
        <button
          className={[
            "sidebar__new",
            isCollapsed ? "sidebar__new--collapsed" : "",
          ].join(" ")}
          type="button"
          onClick={onImport}
          aria-label="导入可视化"
          title="导入可视化"
        >
          <Plus size={18} weight="bold" />
          {!isCollapsed && <span>导入可视化</span>}
        </button>

        {!isCollapsed && (
          <div className="sidebar__section-label">
            <span>项目</span>
            <span>{projects.length}</span>
          </div>
        )}

        <nav className="project-list" aria-label="项目列表">
          {projects.map((project, index) => {
            const isActive = project.id === activeProjectId;
            const isMenuOpen = project.id === openMenuId;
            return (
              <div
                className={[
                  "project-row",
                  isActive ? "project-row--active" : "",
                ]
                  .filter(Boolean)
                  .join(" ")}
                key={project.id}
              >
                <button
                  className="project-row__select"
                  type="button"
                  onClick={() => {
                    onSelect(project.id);
                    onMobileClose();
                  }}
                  title={project.title}
                  aria-current={isActive ? "page" : undefined}
                >
                  {!isCollapsed && (
                    <span className="project-row__index" aria-hidden="true">
                      {formatProjectNumber(index)}
                    </span>
                  )}
                  {project.is_pinned ? (
                    <PushPin size={16} weight="fill" />
                  ) : (
                    <ChartLineUp size={16} />
                  )}
                  {!isCollapsed && (
                    <span className="project-row__title">{project.title}</span>
                  )}
                </button>
                {!isCollapsed && (
                  <div className="project-row__menu-wrap">
                    <button
                      className="project-row__more"
                      type="button"
                      onClick={() =>
                        setOpenMenuId(isMenuOpen ? null : project.id)
                      }
                      aria-label={`打开“${project.title}”的操作菜单`}
                      aria-expanded={isMenuOpen}
                    >
                      <DotsThree size={20} weight="bold" />
                    </button>
                    {isMenuOpen && (
                      <div className="project-menu" role="menu">
                        <button
                          type="button"
                          role="menuitem"
                          onClick={() => {
                            setOpenMenuId(null);
                            onRename(project);
                          }}
                        >
                          <PencilSimple size={16} />
                          重命名
                        </button>
                        <button
                          type="button"
                          role="menuitem"
                          onClick={() => {
                            setOpenMenuId(null);
                            onTogglePin(project);
                          }}
                        >
                          {project.is_pinned ? (
                            <PushPinSlash size={16} />
                          ) : (
                            <PushPin size={16} />
                          )}
                          {project.is_pinned ? "取消置顶" : "置顶"}
                        </button>
                        <button
                          className="project-menu__danger"
                          type="button"
                          role="menuitem"
                          onClick={() => {
                            setOpenMenuId(null);
                            onDelete(project);
                          }}
                        >
                          <Trash size={16} />
                          删除
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </nav>

        {!isCollapsed && (
          <p className="sidebar__trust-note">仅运行你信任的本地 Python 代码</p>
        )}
      </aside>
    </>
  );
}
