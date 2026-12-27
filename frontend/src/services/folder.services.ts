import foldersApi from '@/api/folders/folders.api'
import { toast } from 'vue-sonner'

export async function crearCarpetasService(nombre: string) {
  const req = await foldersApi.crearCarpeta(nombre)

  return req.data
}

export async function subirArchivoCarpetaService(idCarpeta: string, data: FormData) {
  const req = await foldersApi.subirArchivosCarpeta(idCarpeta, data)

  return req.data
}

export async function crearCarpetaAnidadaService(idCarpetaPadre: string, nombreCarpeta: string) {
  const req = await foldersApi.crearCarpetaAnidada(idCarpetaPadre, nombreCarpeta)

  return req.data
}

export async function sendFolderTrashService(idCarpeta: string) {
  const req = await foldersApi.mandarCarpetaPapelera(idCarpeta)

  return req.data
}

export async function restoreFolderService(idCarpeta: string) {
  const req = await foldersApi.restaurarCarpetaPapelera(idCarpeta)

  return req.data
}

export async function deleteFolderPermanentService(idCarpeta: string) {
  const req = await foldersApi.eliminarCarpetaPermanente(idCarpeta)

  return req.data
}

export async function downloadFolderService(id: string, nombre: string) {
  try {
    const req = await foldersApi.descargarCarpeta(id, nombre)

    const contentType =
      typeof req.headers['content-type'] === 'string'
        ? req.headers['content-type']
        : 'application/octet-stream'

    const blob = new Blob([req.data], {
      type: contentType,
    })

    const url = window.URL.createObjectURL(blob)

    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', nombre)
    document.body.appendChild(link)
    link.click()
    link.remove()

    window.URL.revokeObjectURL(url)
  } catch {
    toast.error('Ha ocurrido un error al descargar la carpeta')
  }
}
