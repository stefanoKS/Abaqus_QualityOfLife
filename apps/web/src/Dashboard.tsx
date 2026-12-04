import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  FileText,
  FileDown,
  FolderOpen,
  History,
  ListFilter,
  RotateCcw,
  Square,
  Layers3,
  MapPin,
  Archive,
} from 'lucide-react'
import {
  request,
  elapsed,
  go,
  err,
  recentFiles,
  type DocumentItem,
  type DocumentPage,
  type Job,
  type Revision,
  type RunPage,
} from './api'
import { labelFrom, useI18n, type TranslationKey } from './i18n'
import { useCompatibility } from './Compat'
import { ACTIVE_POLL_MS, IDLE_POLL_MS } from './shared/hooks/polling'
import { FileBar } from './features/files/FileBar'
import { progressOf } from './features/run/progress'

const PAGE_SIZE = 10
const VIEW_KEY = 'abaqus-qol.dashboard-view'
const FOCUS_RUN = 'abaqus-qol.dashboard-focus-run'

type View = {
  docKind: 'all' | 'model' | 'result'
  docPage: number
  docSearch: string
  docAnchor: number | null
  runState: string
  runPage: number
  runAnchor: number | null
  showArchived: boolean
}

function readView(): View {
  const fallback: View = {
    docKind: 'all',
    docPage: 1,
    docSearch: '',
    docAnchor: null,
    runState: '',
    runPage: 1,
    runAnchor: null,
    showArchived: false,
  }
  try {
    const raw = sessionStorage.getItem(VIEW_KEY)
    if (!raw) return fallback
    const parsed = JSON.parse(raw) as Partial<View>
    return { ...fallback, ...parsed }
  } catch {
    return fallback
  }
}

function filename(path: string | null | undefined) {
  return (path ?? '').split(/[\\/]/).pop() ?? ''
}

export function Badge({ value }: { value: string }) {
  const { t } = useI18n()
  return (
    <span
      className={
        'badge ' +
        (value === 'Completed'
          ? 'good'
          : value === 'Failed'
            ? 'bad'
            : value === 'Running' || value === 'Processing results'
              ? 'live'
              : '')
      }
      data-status={value}
      title={value}
    >
      {labelFrom(t, 'state', value)}
    </span>
  )
}

export function JobActions({
  job,
  refresh,
  notify,
}: {
  job: Job
  refresh: () => void
  notify: (s: string) => void
}) {
  const { t } = useI18n()
  const compat = useCompatibility()
  const [busy, setBusy] = useState(false)
  const result = (job.result ?? {}) as {
    state?: string
    available?: boolean
  }
  async function act(kind: string) {
    try {
      await request('/api/jobs/' + job.id + '/' + kind, 'POST')
      refresh()
    } catch (e) {
      notify(err(e))
    }
  }
  async function openResult() {
    if (busy) return
    setBusy(true)
    try {
      if (job.result_file) {
        const opened = await request<Job>('/api/files/result/open', 'POST', {
          path: job.result_file,
        })
        go('results/' + opened.id)
      } else if (result.available) {
        // Historical internal result: no portable file ever existed.
        go('results/' + job.id)
      }
    } catch (e) {
      notify(err(e))
    } finally {
      setBusy(false)
    }
  }
  async function retrySaving() {
    if (busy) return
    setBusy(true)
    try {
      await request('/api/jobs/' + job.id + '/result-file', 'POST', {})
      notify(t('progress.publicationRetried'))
      refresh()
    } catch (e) {
      notify(err(e))
    } finally {
      setBusy(false)
    }
  }
  const extractionActive = ['Queued', 'Running'].includes(job.extraction)
  const extractionRecoverable =
    ['Failed', 'Cancelled'].includes(job.extraction) &&
    ['Succeeded', 'Failed', 'Cancelled'].includes(job.solver)
  const canExtract =
    ['Failed', 'Cancelled'].includes(job.solver) &&
    result.available !== true &&
    !extractionActive &&
    !extractionRecoverable
  const publicationFailed =
    job.publication === 'Failed' && result.available === true && !!job.output_dir
  return (
    <div className="run-actions">
      {(result.available === true || job.status === 'Completed') && (
        <button
          onClick={() => void openResult()}
          disabled={busy}
          data-testid={result.state === 'partial' ? 'open-partial-results' : undefined}
          title={job.result_file || t('dashboard.jobResults')}
        >
          <FileDown />
          {job.result_file
            ? result.state === 'partial'
              ? t('dashboard.openPartialResult')
              : t('dashboard.openResultFile')
            : result.state === 'partial'
              ? t('dashboard.jobPartialResults')
              : t('dashboard.jobResults')}
        </button>
      )}
      {publicationFailed && (
        <button onClick={() => void retrySaving()} disabled={busy} data-testid="retry-saving">
          <RotateCcw />
          {t('progress.retryPublication')}
        </button>
      )}
      <button
        title={t('dashboard.diagnostics')}
        aria-label={t('dashboard.diagnostics')}
        onClick={() => go('diagnostics/' + job.id)}
      >
        <Activity />
      </button>
      {(!['Completed', 'Failed', 'Cancelled', 'Cancel requested'].includes(job.status) ||
        extractionActive) && (
        <button
          title={t('dashboard.cancelJob')}
          aria-label={t('dashboard.cancelJob')}
          disabled={!compat.ok}
          onClick={() => act('cancel')}
        >
          <Square />
        </button>
      )}
      {extractionRecoverable && (
        <button onClick={() => act('retry')} disabled={!compat.ok}>
          <RotateCcw />
          {t('dashboard.retryExtraction')}
        </button>
      )}
      {canExtract && (
        <button onClick={() => act('extract')} disabled={!compat.ok} data-testid="extract-available">
          <RotateCcw />
          {t('run.extractAvailable')}
        </button>
      )}
    </div>
  )
}

function Pager({
  label,
  page,
  pages,
  total,
  onChange,
  testId,
}: {
  label: string
  page: number
  pages: number
  total: number
  onChange: (page: number) => void
  testId: string
}) {
  const { t } = useI18n()
  return (
    <nav className="pager" aria-label={label} data-testid={testId}>
      <span className="pager-count">{t('dashboard.pageCount', { page, pages, total })}</span>
      <button
        type="button"
        onClick={() => onChange(page - 1)}
        disabled={page <= 1}
        aria-label={t('dashboard.previousPage')}
        data-testid={testId + '-prev'}
      >
        <ChevronLeft />
        {t('dashboard.previous')}
      </button>
      <button
        type="button"
        onClick={() => onChange(page + 1)}
        disabled={page >= pages}
        aria-label={t('dashboard.nextPage')}
        data-testid={testId + '-next'}
      >
        {t('dashboard.next')}
        <ChevronRight />
      </button>
    </nav>
  )
}

export default function Dashboard({ notify }: { notify: (s: string) => void }) {
  const { t, formatDate, formatDateTime } = useI18n()
  const saved = useRef<View>(readView())
  const [docKind, setDocKind] = useState<'all' | 'model' | 'result'>(saved.current.docKind)
  const [docPage, setDocPage] = useState(saved.current.docPage)
  const [docSearch, setDocSearch] = useState(saved.current.docSearch)
  const [docAnchor, setDocAnchor] = useState<number | null>(saved.current.docAnchor)
  const [docs, setDocs] = useState<DocumentPage | null>(null)
  const [runState, setRunState] = useState(saved.current.runState)
  const [runPage, setRunPage] = useState(saved.current.runPage)
  const [runAnchor, setRunAnchor] = useState<number | null>(saved.current.runAnchor)
  const [runs, setRuns] = useState<RunPage | null>(null)
  const [showArchived, setShowArchived] = useState(saved.current.showArchived)
  const [busy, setBusy] = useState(false)
  const [focusRun, setFocusRun] = useState<string>(() => {
    try {
      return sessionStorage.getItem(FOCUS_RUN) ?? ''
    } catch {
      return ''
    }
  })
  const focusRow = useRef<HTMLTableRowElement | null>(null)
  const lastRevealedRun = useRef('')
  // Each list owns its own request identity. A poll, a filter change and a page
  // clamp can overlap; only the newest request for that list may render, notify
  // or change the page.
  const documentRequest = useRef(0)
  const runRequest = useRef(0)

  const loadDocuments = useCallback(async () => {
    const ticket = ++documentRequest.current
    const params = new URLSearchParams({
      page: String(docPage),
      page_size: String(PAGE_SIZE),
      kind: docKind,
    })
    if (docSearch.trim()) params.set('search', docSearch.trim())
    if (showArchived) params.set('include_archived', 'true')
    if (docAnchor && docPage > 1) params.set('before', String(docAnchor))
    try {
      const page = await request<DocumentPage>('/api/documents?' + params)
      if (ticket !== documentRequest.current) return
      if (page.pages < docPage && docPage > 1) {
        setDocPage(page.pages)
        return
      }
      setDocs(page)
    } catch (e) {
      if (ticket === documentRequest.current) notify(err(e))
    }
  }, [docPage, docKind, docSearch, docAnchor, showArchived, notify])

  const loadRuns = useCallback(async () => {
    const ticket = ++runRequest.current
    const params = new URLSearchParams({
      page: String(runPage),
      page_size: String(PAGE_SIZE),
    })
    if (runState) params.set('state', runState)
    if (runAnchor && runPage > 1) params.set('before', String(runAnchor))
    try {
      const page = await request<RunPage>('/api/runs/page?' + params)
      if (ticket !== runRequest.current) return
      if (page.pages < runPage && runPage > 1) {
        setRunPage(page.pages)
        return
      }
      setRuns(page)
    } catch (e) {
      if (ticket === runRequest.current) notify(err(e))
    }
  }, [runPage, runState, runAnchor, notify])

  useEffect(() => {
    void loadDocuments()
  }, [loadDocuments])
  useEffect(() => {
    void loadRuns()
  }, [loadRuns])
  useEffect(() => {
    const active = (runs?.active ?? 0) > 0
    const timer = window.setInterval(
      () => {
        void loadDocuments()
        void loadRuns()
      },
      active ? ACTIVE_POLL_MS : IDLE_POLL_MS,
    )
    return () => window.clearInterval(timer)
  }, [runs?.active, loadDocuments, loadRuns])
  // One-time migration of the pre-index browser recent-file list. Paths are
  // verified as portable containers server-side; an unreadable/stale entry is
  // skipped. The marker prevents a reload from reopening the same legacy file
  // as a new revision every time.
  useEffect(() => {
    const marker = 'abaqus-qol.documents-imported'
    try {
      if (localStorage.getItem(marker)) return
    } catch {
      return
    }
    const paths = recentFiles().map((row) => row.path)
    if (!paths.length) return
    let live = true
    request<DocumentItem[]>('/api/documents/import', 'POST', { paths })
      .then(() => {
        try {
          localStorage.setItem(marker, '1')
        } catch {
          // Re-running the idempotent canonical import is harmless.
        }
        if (live) void loadDocuments()
      })
      .catch(() => {
        // A stale legacy path never blocks the dashboard.
      })
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  useEffect(() => {
    try {
      sessionStorage.setItem(
        VIEW_KEY,
        JSON.stringify({
          docKind,
          docPage,
          docSearch,
          docAnchor,
          runState,
          runPage,
          runAnchor,
          showArchived,
        } satisfies View),
      )
    } catch {
      // The view is a convenience; a denied write changes nothing else.
    }
  }, [docKind, docPage, docSearch, docAnchor, runState, runPage, runAnchor, showArchived])
  useEffect(() => {
    if (!focusRow.current || focusRun === lastRevealedRun.current) return
    focusRow.current.scrollIntoView({ block: 'center' })
    lastRevealedRun.current = focusRun
  }, [focusRun, runs])

  function changeDocPage(page: number) {
    setDocAnchor(page > 1 ? Date.now() / 1000 : null)
    setDocPage(Math.max(1, page))
  }
  function changeRunPage(page: number) {
    setRunAnchor(page > 1 ? Date.now() / 1000 : null)
    setRunPage(Math.max(1, page))
  }
  function focusRunRow(id: string) {
    setFocusRun(id)
    try {
      sessionStorage.setItem(FOCUS_RUN, id)
    } catch {
      // Focus survives this page only.
    }
  }

  async function openDocument(row: DocumentItem) {
    if (busy) return
    setBusy(true)
    try {
      if (row.kind === 'result') {
        const job = await request<Job>('/api/files/result/open', 'POST', {
          path: row.path,
        })
        go('results/' + job.id)
      } else if (!row.path) {
        if (!row.revision) throw new Error(t('dashboard.documentUnavailable'))
        go('workspace/' + row.revision)
      } else {
        const opened = await request<{
          revision: Revision
          path: string
          sha256: string
          document: string
        }>('/api/files/model/open-info', 'POST', { path: row.path })
        try {
          sessionStorage.setItem(
            'abaqus-qol.activeDocument',
            JSON.stringify({
              project: opened.revision.project,
              revision: opened.revision.id,
              name: opened.revision.setup.name,
              path: opened.path,
              sha: opened.sha256,
              fileRevision: opened.revision.id,
              dirty: false,
            }),
          )
        } catch {
          // The workspace still opens the revision.
        }
        go('workspace/' + opened.revision.id)
      }
    } catch (e) {
      notify(err(e))
    } finally {
      setBusy(false)
    }
  }

  /**
   * A relocation refusal keeps its machine code so the Japanese and English
   * interfaces can say whether to Locate again or to Open the file as a separate
   * document. Unknown codes still show the server message.
   */
  function documentError(text: string) {
    const match = /^documents\.relocate\.([a-z_]+):\s*(.*)$/.exec(text)
    if (!match) return text
    const key = ('dashboard.relocate.' + match[1]) as TranslationKey
    const localized = t(key)
    return localized === key ? text : localized
  }

  async function locate(row: DocumentItem) {
    if (busy) return
    setBusy(true)
    try {
      const suffix = row.kind === 'model' ? '.aqmodel' : '.aqresult'
      const picked = await request<{ path: string }>(
        '/api/files/pick?mode=file&suffix=' +
          encodeURIComponent(suffix) +
          '&title=' +
          encodeURIComponent(t('dashboard.locateDocument')),
      )
      if (!picked.path) return
      await request('/api/documents/' + row.id + '/relocate', 'POST', { path: picked.path })
      await loadDocuments()
      notify(t('dashboard.documentLocated', { name: row.name }))
    } catch (e) {
      notify(documentError(err(e)))
    } finally {
      setBusy(false)
    }
  }

  const stateOptions = [
    '',
    'Queued',
    'Running',
    'Waiting for license',
    'Processing results',
    'Completed',
    'Failed',
    'Cancelled',
  ]
  return (
    <main className="dashboard page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            <Layers3 size={15} /> {t('dashboard.eyebrow')}
          </div>
          <h1>{t('dashboard.title')}</h1>
        </div>
        <label className="check archive-toggle">
          <input
            type="checkbox"
            checked={showArchived}
            onChange={(event) => setShowArchived(event.target.checked)}
          />
          <Archive size={14} /> {t('dashboard.showArchived')}
        </label>
      </div>
      <FileBar notify={notify} onChanged={() => void loadDocuments()} />

      <section className="card document-card" data-testid="document-list">
        <div className="card-heading">
          <h2>
            <FolderOpen />
            {t('dashboard.fileDocuments')} <small>{docs?.total ?? 0}</small>
          </h2>
          <div className="filters" data-testid="document-filters">
            <ListFilter />
            <select
              aria-label={t('dashboard.filterDocumentKind')}
              value={docKind}
              onChange={(event) => {
                setDocKind(event.target.value as View['docKind'])
                setDocAnchor(null)
                setDocPage(1)
              }}
            >
              <option value="all">{t('dashboard.allDocuments')}</option>
              <option value="model">{t('dashboard.modelDocuments')}</option>
              <option value="result">{t('dashboard.resultDocuments')}</option>
            </select>
            <input
              type="search"
              className="document-search"
              aria-label={t('dashboard.searchDocuments')}
              placeholder={t('dashboard.searchDocuments')}
              value={docSearch}
              onChange={(event) => {
                setDocSearch(event.target.value)
                setDocAnchor(null)
                setDocPage(1)
              }}
            />
          </div>
        </div>
        {docs?.items.length ? (
          <div className="table-scroll" role="region" aria-label={t('dashboard.documentsRegion')} tabIndex={0}>
            <table>
              <thead>
                <tr>
                  {[
                    t('dashboard.colDocument'),
                    t('dashboard.colType'),
                    t('dashboard.colFolder'),
                    t('dashboard.colLastUsed'),
                    t('dashboard.colOutput'),
                  ].map((heading) => (
                    <th key={heading}>{heading}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {docs.items.map((row) => (
                  <tr
                    key={row.id}
                    data-document-source={row.source}
                    data-document-kind={row.kind}
                    className={row.missing ? 'document-missing' : undefined}
                  >
                    <td>
                      <strong title={row.path || row.name}>{row.name}</strong>
                      <small>
                        {row.source === 'draft'
                          ? t('dashboard.unsavedBadge')
                          : row.source === 'legacy'
                            ? t('dashboard.legacyBadge')
                            : row.kind === 'model'
                              ? t('dashboard.modelDocuments')
                              : t('dashboard.resultDocuments')}
                        {row.archived ? ' · ' + t('dashboard.archivedBadge') : ''}
                        {row.missing ? ' · ' + t('dashboard.missingBadge') : ''}
                        {row.changed ? ' · ' + t('dashboard.changedBadge') : ''}
                      </small>
                    </td>
                    <td data-label={t('dashboard.colType')}>
                      {row.kind === 'model' ? <Layers3 /> : <FileText />}
                    </td>
                    <td data-label={t('dashboard.colFolder')} className="document-folder">
                      {row.folder || '—'}
                    </td>
                    <td data-label={t('dashboard.colLastUsed')}>{formatDate(row.last_used)}</td>
                    <td data-label={t('dashboard.colOutput')}>
                      <div className="run-actions">
                        <button
                          type="button"
                          onClick={() => void openDocument(row)}
                          disabled={busy || row.missing}
                          data-testid="open-document"
                        >
                          <FolderOpen />
                          {row.kind === 'model' && !row.path
                            ? t('dashboard.openDraft')
                            : t('dashboard.open')}
                        </button>
                        {row.missing && (
                          <button type="button" onClick={() => void locate(row)} disabled={busy}>
                            <MapPin />
                            {t('dashboard.locate')}
                          </button>
                        )}
                        {row.kind === 'model' && row.source !== 'file' && (
                          <button
                            type="button"
                            disabled={busy || row.archived || !row.revision}
                            onClick={() => go('workspace/' + row.revision + '/save-as')}
                          >
                            {t('file.saveAs')}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty">
            <FolderOpen />
            <h3>{t('dashboard.noDocuments')}</h3>
            <p>{t('dashboard.noDocumentsHint')}</p>
          </div>
        )}
        <Pager
          label={t('dashboard.documentsPager')}
          page={docs?.page ?? 1}
          pages={docs?.pages ?? 1}
          total={docs?.total ?? 0}
          onChange={changeDocPage}
          testId="documents-pager"
        />
      </section>

      <section className="card run-card" data-testid="run-list">
        <div className="card-heading">
          <h2>
            <History />
            {t('dashboard.runs')} <small>{runs?.total ?? 0}</small>
            {(runs?.active ?? 0) > 0 && (
              <span className="badge live" data-testid="active-run-count">
                {t('dashboard.activeRuns', { count: runs?.active ?? 0 })}
              </span>
            )}
          </h2>
          <div className="filters" data-testid="run-filters">
            <ListFilter />
            <select
              aria-label={t('dashboard.filterStatus')}
              title={runState ? labelFrom(t, 'state', runState) : t('dashboard.allStatuses')}
              value={runState}
              onChange={(event) => {
                setRunState(event.target.value)
                setRunAnchor(null)
                setRunPage(1)
              }}
            >
              <option value="">{t('dashboard.allStatuses')}</option>
              {stateOptions
                .filter((value) => value)
                .map((value) => (
                  <option key={value} value={value}>
                    {labelFrom(t, 'state', value)}
                  </option>
                ))}
            </select>
          </div>
        </div>
        {runs?.items.length ? (
          <div
            className="table-scroll"
            data-testid="run-table-scroll"
            role="region"
            aria-label={t('dashboard.runsRegion')}
            tabIndex={0}
          >
            <table>
              <thead>
                <tr>
                  {[
                    t('dashboard.colRun'),
                    t('dashboard.colProgress'),
                    t('dashboard.colState'),
                    t('dashboard.colSubmitted'),
                    t('dashboard.colElapsed'),
                    t('dashboard.colOutput'),
                  ].map((heading) => (
                    <th key={heading}>{heading}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {runs.items.map((r) => {
                  const progress = progressOf(r, null)
                  const percent =
                    progress.determinate && progress.percent !== null
                      ? Math.round(progress.percent)
                      : null
                  return (
                    <tr
                      key={r.id}
                      data-run-status={r.status}
                      data-run-id={r.id}
                      ref={r.id === focusRun ? focusRow : undefined}
                      className={r.id === focusRun ? 'focused-row' : undefined}
                      onClick={() => {
                        focusRunRow(r.id)
                        if (r.output_dir) {
                          try {
                            // Open result… starts in the focused run's captured
                            // folder, then the active model, then the last used.
                            sessionStorage.setItem(
                              'abaqus-qol.dashboard-focus-run-folder',
                              r.output_dir,
                            )
                          } catch {
                            // The picker falls back to the active document.
                          }
                        }
                      }}
                    >
                      <td>
                        <strong title={r.name}>{r.name}</strong>
                        <small>
                          {r.model_path ? filename(r.model_path) : r.project_name} · {r.dimension} · Rev{' '}
                          {r.number}
                        </small>
                        <small className="run-identity">
                          {t('dashboard.runId')} {r.id.slice(0, 8)} · {formatDateTime(r.created)}
                        </small>
                        {r.result_file && (
                          <small className="run-identity" title={r.result_file}>
                            {filename(r.result_file)}
                          </small>
                        )}
                      </td>
                      <td data-label={t('dashboard.colProgress')}>
                        <div
                          className="progress-compact"
                          data-testid="run-progress-compact"
                          data-determinate={progress.determinate}
                        >
                          <div
                            className={
                              'progress-track' + (progress.determinate ? '' : ' indeterminate')
                            }
                            role="progressbar"
                            aria-valuemin={0}
                            aria-valuemax={100}
                            aria-valuenow={percent ?? undefined}
                            aria-label={t('progress.simulatedProgress')}
                          >
                            {percent !== null && <span style={{ width: percent + '%' }} />}
                          </div>
                          <strong data-testid="run-percent">
                            {percent === null ? '—' : percent + '%'}
                          </strong>
                          <small>{t(('progress.stage.' + progress.stage) as TranslationKey)}</small>
                        </div>
                      </td>
                      <td data-label={t('dashboard.colState')}>
                        <Badge value={r.status} />
                        <small>
                          {labelFrom(t, 'phase', r.phase)}
                          {r.increment != null
                            ? ' · ' + t('dashboard.increment', { value: r.increment })
                            : ''}
                        </small>
                      </td>
                      <td data-label={t('dashboard.colSubmitted')}>{formatDate(r.created)}</td>
                      <td data-label={t('dashboard.colElapsed')}>{elapsed(r)}</td>
                      <td data-label={t('dashboard.colOutput')}>
                        <JobActions job={r} notify={notify} refresh={() => void loadRuns()} />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty">
            <History />
            <h3>{runs?.total ? t('dashboard.noMatchingRuns') : t('dashboard.noRuns')}</h3>
            <p>{runs?.total ? t('dashboard.noMatchingHint') : t('dashboard.noRunsHint')}</p>
          </div>
        )}
        <Pager
          label={t('dashboard.runsPager')}
          page={runs?.page ?? 1}
          pages={runs?.pages ?? 1}
          total={runs?.total ?? 0}
          onChange={changeRunPage}
          testId="runs-pager"
        />
      </section>
    </main>
  )
}
