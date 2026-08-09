import { WarningCircle, X } from "@phosphor-icons/react";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  createProject,
  deleteProject,
  getProjects,
  patchProject,
} from "./api";
import { AppSidebar } from "./components/AppSidebar";
import { AiStudioDialog } from "./components/ai/AiStudioDialog";
import { EmptyState } from "./components/EmptyState";
import { ImportDialog } from "./components/ImportDialog";
import { ProjectSession } from "./components/ProjectSession";
import { formatProjectNumber } from "./projectDisplay";
import type { Project, ProjectCreate } from "./types";

function sortProjects(projects: Project[]): Project[] {
  return projects.toSorted((left, right) => {
    if (left.is_pinned !== right.is_pinned) {
      return left.is_pinned ? -1 : 1;
    }
    return right.updated_at.localeCompare(left.updated_at);
  });
}

export default function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [isCodeOpen, setIsCodeOpen] = useState(false);
  const [isImportOpen, setIsImportOpen] = useState(false);
  const [isImporting, setIsImporting] = useState(false);
  const [isAiOpen, setIsAiOpen] = useState(false);
  const [appError, setAppError] = useState<string | null>(null);

  const activeProject = useMemo(
    () => projects.find((project) => project.id === activeProjectId) ?? null,
    [activeProjectId, projects],
  );
  const activeProjectNumber = useMemo(() => {
    const index = projects.findIndex((project) => project.id === activeProjectId);
    return index >= 0 ? formatProjectNumber(index) : "000";
  }, [activeProjectId, projects]);

  const loadProjects = useCallback(async () => {
    try {
      const loadedProjects = sortProjects(await getProjects());
      setProjects(loadedProjects);
      setActiveProjectId((currentId) => {
        if (currentId && loadedProjects.some((project) => project.id === currentId)) {
          return currentId;
        }
        return null;
      });
    } catch (error) {
      setAppError(error instanceof Error ? error.message : "无法读取项目列表。");
    }
  }, []);

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  async function handleCreate(payload: ProjectCreate) {
    setIsImporting(true);
    try {
      const createdProject = await createProject(payload);
      setProjects((current) => sortProjects([createdProject, ...current]));
      setActiveProjectId(createdProject.id);
      setIsImportOpen(false);
      setIsMobileSidebarOpen(false);
    } finally {
      setIsImporting(false);
    }
  }

  async function handleRename(project: Project) {
    const nextTitle = window.prompt("输入新的项目名称", project.title)?.trim();
    if (!nextTitle || nextTitle === project.title) {
      return;
    }
    try {
      const updated = await patchProject(project.id, { title: nextTitle });
      setProjects((current) =>
        sortProjects(current.map((item) => (item.id === updated.id ? updated : item))),
      );
    } catch (error) {
      setAppError(error instanceof Error ? error.message : "重命名失败。");
    }
  }

  async function handleTogglePin(project: Project) {
    try {
      const updated = await patchProject(project.id, {
        is_pinned: !project.is_pinned,
      });
      setProjects((current) =>
        sortProjects(current.map((item) => (item.id === updated.id ? updated : item))),
      );
    } catch (error) {
      setAppError(error instanceof Error ? error.message : "置顶操作失败。");
    }
  }

  async function handleDelete(project: Project) {
    if (!window.confirm(`确定删除“${project.title}”吗？此操作无法撤销。`)) {
      return;
    }
    try {
      await deleteProject(project.id);
      setProjects((current) => current.filter((item) => item.id !== project.id));
      if (activeProjectId === project.id) {
        const remaining = projects.filter((item) => item.id !== project.id);
        setActiveProjectId(remaining[0]?.id ?? null);
      }
    } catch (error) {
      setAppError(error instanceof Error ? error.message : "删除失败。");
    }
  }

  return (
    <div className="app-shell">
      <AppSidebar
        projects={projects}
        activeProjectId={activeProjectId}
        isCollapsed={isSidebarCollapsed}
        isMobileOpen={isMobileSidebarOpen}
        onSelect={setActiveProjectId}
        onImport={() => setIsImportOpen(true)}
        onAiCreate={() => setIsAiOpen(true)}
        onCollapse={() => setIsSidebarCollapsed((current) => !current)}
        onMobileClose={() => setIsMobileSidebarOpen(false)}
        onRename={handleRename}
        onTogglePin={handleTogglePin}
        onDelete={handleDelete}
      />

      {activeProject ? (
        <ProjectSession
          key={activeProject.id}
          project={activeProject}
          projectNumber={activeProjectNumber}
          isCodeOpen={isCodeOpen}
          onCodeToggle={() => setIsCodeOpen((current) => !current)}
          onSidebarOpen={() => setIsMobileSidebarOpen(true)}
        />
      ) : (
        <EmptyState
          projectCount={projects.length}
          onImport={() => setIsImportOpen(true)}
          onAiCreate={() => setIsAiOpen(true)}
        />
      )}

      {isImportOpen && (
        <ImportDialog
          isSubmitting={isImporting}
          onClose={() => {
            if (!isImporting) {
              setIsImportOpen(false);
            }
          }}
          onSubmit={handleCreate}
        />
      )}

      {isAiOpen && (
        <AiStudioDialog
          onClose={() => setIsAiOpen(false)}
          onCreated={(createdProject) => {
            setProjects((current) => sortProjects([createdProject, ...current]));
            setActiveProjectId(createdProject.id);
            setIsAiOpen(false);
          }}
        />
      )}

      {appError && (
        <div className="app-error" role="alert">
          <WarningCircle size={18} weight="duotone" />
          <span>{appError}</span>
          <button
            className="icon-button"
            type="button"
            onClick={() => setAppError(null)}
            aria-label="关闭错误提示"
          >
            <X size={17} />
          </button>
        </div>
      )}
    </div>
  );
}
