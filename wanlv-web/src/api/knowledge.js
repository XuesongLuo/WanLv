import request from '@/utils/request'

export function listKnowledgeDocumentsApi() {
  return request.get('/knowledge/documents')
}

export function saveKnowledgeDocumentApi(data) {
  return request.post('/knowledge/documents', data)
}

export function deleteKnowledgeDocumentApi(filename) {
  return request.delete(`/knowledge/documents/${encodeURIComponent(filename)}`)
}

export async function uploadKnowledgeFilesApi(files) {
  const savedFiles = []
  const rejectedFiles = []

  for (const file of files) {
    const filename = file?.name || ''
    const suffix = filename.split('.').pop()?.toLowerCase()

    if (!['txt', 'md'].includes(suffix)) {
      rejectedFiles.push(filename || 'unnamed-file')
      continue
    }

    const content = await file.text()
    const result = await saveKnowledgeDocumentApi({ filename, content })
    savedFiles.push(result?.filename || filename)
  }

  return {
    message: savedFiles.length ? '知识文档已保存' : '没有可保存的知识文档',
    saved_files: savedFiles,
    rejected_files: rejectedFiles,
  }
}

export function trainKnowledgeApi() {
  return request.post('/knowledge/train')
}
