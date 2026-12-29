import filesApi from '@/api/files/files.api'
import type { DescargarArchivoResponse } from '@/api/types/types'
import { useDownloadStore } from '@/stores/download.store'
import { toast } from 'vue-sonner'

export function formatDateService(fecha: string) {
  const date = new Date(fecha)

  return date.toLocaleDateString('es-ES') + ' ' + date.toLocaleTimeString('es-ES')
}

export function formatearTamañoService(bytes: number, decimales: number = 2) {
  if (!bytes) return '0 B'

  const unidades = ['B', 'KB', 'MB', 'GB', 'TB']
  const k = 1024

  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${Number.parseFloat((bytes / k ** i).toFixed(decimales))} ${unidades[i]}`
}

export async function insertarFilesService(data: FormData) {
  const req = await filesApi.subirArchivosUsuario(data)

  return req.data
}

function descargarDesdeUrl(url: string, nombre: string) {
  const link = document.createElement('a')

  link.href = url
  link.download = nombre
  link.rel = 'noopener noreferrer'
  document.body.appendChild(link)
  link.click()
  link.remove()
}

function guardarDescarga(blob: Blob, nombre: string) {
  const url = URL.createObjectURL(blob)

  descargarDesdeUrl(url, nombre)
  URL.revokeObjectURL(url)
}

export async function downloadFileService(id: string, nombre: string) {
  const downloadStore = useDownloadStore()

  try {
    const req = await filesApi.descargarArchivo(id, nombre)
    const disposition = req.headers['content-disposition']

    const esArchivo = disposition?.toLowerCase().startsWith('attachment')

    // Si nos devuelve un archivo el back (usa guardado local) lo descargamos directamente
    // si no, descargamos de forma nativa con la url presigned de S3 sin cargar el archivo en RAM
    if (esArchivo) {
      guardarDescarga(req.data, nombre)
      downloadStore.porcentaje = 100
      downloadStore.estado = 'completado'
    } else {
      const texto = await req.data.text()
      const dataJson: DescargarArchivoResponse = JSON.parse(texto)

      descargarDesdeUrl(dataJson.url, dataJson.nombre_original)
      downloadStore.estado = 'iniciada'
    }
  } catch {
    downloadStore.estado = 'error'
    toast.error('Ha ocurrido un error al descargar los archivos')
  }
}

export async function sendFileTrashService(idArchivo: string) {
  const req = await filesApi.mandarArchivoPapelera(idArchivo)

  return req.data
}

export async function restoreFileService(idArchivo: string) {
  const req = await filesApi.restaurarArchivoPapelera(idArchivo)

  return req.data
}

export async function deleteFilePermanentService(idArchivo: string) {
  const req = await filesApi.eliminarArchivoPermanente(idArchivo)

  return req.data
}
