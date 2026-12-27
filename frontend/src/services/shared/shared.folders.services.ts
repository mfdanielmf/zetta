import sharedApi from '@/api/shared/shared.api'
import type { ShareFolderRequest } from '@/api/types/types'
import axios from 'axios'
import { toast } from 'vue-sonner'

export async function getSharedFoldersByMeService() {
  try {
    const req = await sharedApi.obtenerCarpetasCompartidasPorMi()

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener las carpetas compartidas', {
        id: 'error-shared-folders',
      })
    } else {
      toast.error('Error al obtener las carpetas compartidas', { id: 'error-shared-folders' })
    }
    throw e
  }
}

export async function shareFolderService(data: ShareFolderRequest) {
  const req = await sharedApi.compartirCarpeta(data)

  return req.data
}

export async function getReceivedFoldersService() {
  try {
    const req = await sharedApi.obtenerCarpetasRecibidas()

    return req.data
  } catch (e: unknown) {
    if (axios.isAxiosError(e)) {
      toast.error(e.response?.data?.detail || 'Error al obtener las carpetas recibidas', {
        id: 'error-received-folders',
      })
    } else {
      toast.error('Error al obtener las carpetas recibidas', { id: 'error-received-folders' })
    }
    throw e
  }
}
