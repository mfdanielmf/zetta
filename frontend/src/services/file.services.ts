import filesApi from '@/api/files/files.api'
import type { DescargarArchivoResponse } from '@/api/types/types'
import { useDownloadStore } from '@/stores/download.store'
import axios from 'axios'
import { toast } from 'vue-sonner'

export async function getFilesUserService() {
  try {
    const req = await filesApi.obtenerArchivosUsuario()

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener los archivos')
    } else {
      toast.error('Error al obtener los archivos')
    }
  }
}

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

function guardarDescarga(blob: Blob, nombre: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = nombre
  document.body.appendChild(link)
  link.click()
  link.remove()

  URL.revokeObjectURL(url)
}

export async function downloadFileService(id: string, nombre: string) {
  const downloadStore = useDownloadStore()

  try {
    const req = await filesApi.descargarArchivo(id, nombre)
    const disposition = req.headers['content-disposition']

    const esArchivo = disposition?.toLowerCase().startsWith('attachment')

    // Si nos devuelve un archivo el back (usa guardado local) lo descargamos directamente
    // si no, tenemos que hacer la peticion a la url a s3 con la url presigned del json
    if (esArchivo) {
      guardarDescarga(req.data, nombre)
    } else {
      const texto = await req.data.text()
      const dataJson: DescargarArchivoResponse = await JSON.parse(texto)

      const descarga = await filesApi.descargarDesdeS3(dataJson.url)
      guardarDescarga(descarga.data, dataJson.nombre_original)
    }

    downloadStore.porcentaje = 100
    downloadStore.estado = 'completado'
  } catch {
    downloadStore.estado = 'error'
    toast.error('Ha ocurrido un error al descargar los archivos')
  }
}

export async function sendFileTrashService(idArchivo: string) {
  const req = await filesApi.mandarArchivoPapelera(idArchivo)

  return req.data
}

export async function getFilesTrashService() {
  try {
    const req = await filesApi.obtenerArchivosPapelera()

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener los archivos')
    } else {
      toast.error('Error al obtener los archivos')
    }
  }
}

export async function restoreFileService(idArchivo: string) {
  const req = await filesApi.restaurarArchivoPapelera(idArchivo)

  return req.data
}

export async function deleteFilePermanentService(idArchivo: string) {
  const req = await filesApi.eliminarArchivoPermanente(idArchivo)

  return req.data
}
