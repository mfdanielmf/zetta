import type { components } from './backend.types'

// AUTH
export type UserRequest = components['schemas']['UserCreate']
export type UserReturn = components['schemas']['UserReturn']
export type RegisterResponse = components['schemas']['RegisterResponse']
export type LoginRequest = components['schemas']['LoginRequest']
export type LoginResponse = components['schemas']['LoginResponse']
export type MeResponse = components['schemas']['MeResponse']

// FILES
export type GetFilesResponse = components['schemas']['PaginatedFileResponse']
export type PostFilesResponse = components['schemas']['FileResponse']
export type SendFileTrashResponse = components['schemas']['AddFileTrashResponse']
export type GetFilesTrashResponse = components['schemas']['FileBase'][]
export type RestoreFileResponse = components['schemas']['RestoreFileResponse']
export type DeleteFilePermanentResponse = components['schemas']['DeleteFilePermanentResponse']
export type DescargarArchivoResponse = components['schemas']['DescargarArchivoResponse']

// FOLDERS
export type CreateFolderResponse = components['schemas']['FolderResponse']
export type GetFoldersResponse = components['schemas']['PaginatedFolderResponse']
export type GetFilesFolderResponse = components['schemas']['PaginatedFileResponse']
export type UploadFileFolderResponse = components['schemas']['UploadFileFolderResponse']
export type CreateFolderAnidadaResponse = components['schemas']['FolderResponse']
export type GetFoldersAnidada = components['schemas']['PaginatedFolderResponse']
export type SendFolderTrashResponse = components['schemas']['AddFolderTrashResponse']
export type GetFoldersTrashResponse = components['schemas']['FolderBase'][]
export type RestoreFolderResponse = components['schemas']['RestoreFolderResponse']
export type DeleteFolderPermanentResponse = components['schemas']['DeleteFolderPermanentResponse']
export type GetFilesFolderTrashResponse = components['schemas']['FileBase'][]
export type GetFoldersAnidadaTrashResponse = components['schemas']['FolderBase'][]

// SHARED
export type GetSharedFilesByMeResponse = components['schemas']['ArchivoCompartidoBase'][]
export type GetSharedFoldersByMeResponse = components['schemas']['CarpetaCompartidaBase'][]
export type GetReceivedFilesResponse = components['schemas']['ArchivoCompartidoBase'][]
export type ShareFileRequest = components['schemas']['ShareFileRequest']
export type ShareFileResponse = components['schemas']['ShareFileResponse']
export type ShareFolderRequest = components['schemas']['ShareFolderRequest']
export type ShareFolderResponse = components['schemas']['ShareFolderResponse']
export type GetReceivedFoldersResponse = components['schemas']['CarpetaCompartidaBase'][]
export type SharedFolderItem = components['schemas']['SharedFolderItem']
export type SharedFileItem = components['schemas']['SharedFileItem']

//ITEMS
export type GetItemsResponse = components['schemas']['PaginatedItemResponse']
export type ReordenarItemRequest = components['schemas']['ReordenarItemRequest']
export type GetFolderItemsResponse = components['schemas']['PaginatedItemResponse']
export type GetItemsTrashResponse = components['schemas']['PaginatedItemResponse']
export type GetItemsFolderTrashResponse = components['schemas']['PaginatedItemResponse']
export type GetReceivedItemsResponse = components['schemas']['PaginatedSharedItemResponse']
export type GetSentItemsResponse = components['schemas']['PaginatedSharedItemResponse']
export type FileItem = components['schemas']['FileItem']
export type FolderItem = components['schemas']['FolderItem']

//MULTIPLE
export type ItemMultipleRequest = components['schemas']['ItemMultipleRequest'][]
export type MultipleItemResponse = components['schemas']['MultipleItemResponse']
export type ShareMultipleItemsRequest = components['schemas']['ShareMultipleItemsRequest']
export type ShareMultipleItemsResponse = components['schemas']['MultipleItemResponse']

//FAVORITE
export type GetFavoriteItemsResponse = components['schemas']['PaginatedFavoriteItemReponse']
export type FavoriteFolder = components['schemas']['FavoriteFolderBase']
export type FavoriteFile = components['schemas']['FavoriteFileBase']
