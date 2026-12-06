import axios from 'axios'
import { useUploadStore } from '@/stores/upload.store'
import api from '../axios.config'
import type {
  DeleteFilePermanentResponse,
  GetFilesResponse,
  GetFilesTrashResponse,
  PostFilesResponse,
  RestoreFileResponse,
  SendFileTrashResponse,
} from '../types/types'
import { useDownloadStore } from '@/stores/download.store'

const URL = '/api/files'

export default {
  obtenerArchivosUsuario() {
    return api().get<GetFilesResponse>(URL)
  },
  async subirArchivosUsuario(data: FormData) {
    const uploadStore = useUploadStore()
    uploadStore.estado = 'subiendo'

    try {
      const res = await api().post<PostFilesResponse>(URL, data, {
        onUploadProgress: ({ loaded, total }) => {
          uploadStore.setPorcentaje(loaded, total ?? 0)
        },
      })

      uploadStore.estado = 'completado'

      return res
    } catch (e: unknown) {
      uploadStore.estado = 'error'

      throw e
    }
  },
  descargarArchivo(id: string, nombre: string) {
    const downloadStore = useDownloadStore()
    downloadStore.reset()
    downloadStore.estado = 'preparando'
    downloadStore.nombreDescarga = nombre

    return api().get<Blob>(`${URL}/${id}`, {
      responseType: 'blob',
      onDownloadProgress: ({ loaded, total, event }) => {
        const xhr = event?.target as XMLHttpRequest | null | undefined

        const tipoContenido = xhr?.getResponseHeader('Content-Disposition')

        if (!tipoContenido?.toLowerCase().startsWith('attachment')) return

        downloadStore.estado = 'descargando'
        downloadStore.setPorcentaje(loaded, total ?? 0)
      },
    })
  },
  descargarDesdeS3(url: string) {
    const downloadStore = useDownloadStore()

    // No usamos nuestro cliente custom para no enviar el token de sesion a s3 porque rechaza la conexión
    return axios.get<Blob>(url, {
      responseType: 'blob',
      onDownloadProgress: ({ loaded, total }) => {
        downloadStore.estado = 'descargando'
        downloadStore.setPorcentaje(loaded, total ?? 0)
      },
    })
  },
  mandarArchivoPapelera(idArchivo: string) {
    return api().delete<SendFileTrashResponse>(URL + `/${idArchivo}`)
  },
  obtenerArchivosPapelera() {
    return api().get<GetFilesTrashResponse>(URL + '/trash')
  },
  restaurarArchivoPapelera(idArchivo: string) {
    return api().put<RestoreFileResponse>(URL + `/${idArchivo}/restaurar`)
  },
  eliminarArchivoPermanente(idArchivo: string) {
    return api().delete<DeleteFilePermanentResponse>(URL + `/trash/${idArchivo}`)
  },
}
