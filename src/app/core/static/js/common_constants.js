var ERROR_TYPE ={
    BUSINESS : "business_error",
    EXCEPTION : "exception",
};

COMMON = {
    APP_NAME : "App"
};

PROCESSING_MODE = {
    CREATE : "create",
    UPDATE : "update"
};

const MIME_TYPES = {
    // Audio
    '.aac': 'audio/aac',
    '.mid': 'audio/midi',
    '.midi': 'audio/midi',
    '.mp3': 'audio/mpeg',
    '.oga': 'audio/ogg',
    '.opus': 'audio/opus',
    '.wav': 'audio/wav',
    '.weba': 'audio/webm',
    '.3gp': 'audio/3gpp',
    '.3g2': 'audio/3gpp2',

    // Video
    '.avi': 'video/x-msvideo',
    '.mpeg': 'video/mpeg',
    '.ogv': 'video/ogg',
    '.mp4': 'video/mp4',
    '.ts': 'video/mp2t',
    '.webm': 'video/webm',
    '.3gp': 'video/3gpp',
    '.3g2': 'video/3gpp2',
    '.m4v': 'video/x-m4v',
    '.mkv': 'video/x-matroska',

    // Images
    '.bmp': 'image/bmp',
    '.gif': 'image/gif',
    '.ico': 'image/vnd.microsoft.icon',
    '.jpeg': 'image/jpeg',
    '.jpg': 'image/jpeg',
    '.png': 'image/png',
    '.svg': 'image/svg+xml',
    '.tif': 'image/tiff',
    '.tiff': 'image/tiff',
    '.webp': 'image/webp',

    // Text
    '.css': 'text/css',
    '.csv': 'text/csv',
    '.html': 'text/html',
    '.htm': 'text/html',
    '.ics': 'text/calendar',
    '.js': 'text/javascript',
    '.json': 'application/json',
    '.jsonld': 'application/ld+json',
    '.md': 'text/markdown',
    '.txt': 'text/plain',
    '.yaml': 'text/yaml',
    '.yml': 'text/yaml',

    // Fonts
    '.otf': 'font/otf',
    '.ttf': 'font/ttf',
    '.woff': 'font/woff',
    '.woff2': 'font/woff2',

    // Documents
    '.pdf': 'application/pdf',
    '.doc': 'application/msword',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.ppt': 'application/vnd.ms-powerpoint',
    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    '.xls': 'application/vnd.ms-excel',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.odt': 'application/vnd.oasis.opendocument.text',
    '.ods': 'application/vnd.oasis.opendocument.spreadsheet',
    '.odp': 'application/vnd.oasis.opendocument.presentation',
    '.rtf': 'application/rtf',

    // Archives
    '.7z': 'application/x-7z-compressed',
    '.bz': 'application/x-bzip',
    '.bz2': 'application/x-bzip2',
    '.gz': 'application/gzip',
    '.rar': 'application/x-rar-compressed',
    '.tar': 'application/x-tar',
    '.zip': 'application/zip',

    // Code Source
    '.c': 'text/x-c',
    '.cpp': 'text/x-c++',
    '.cxx': 'text/x-c++',
    '.h': 'text/x-c',
    '.hpp': 'text/x-c++',
    '.hxx': 'text/x-c++',
    '.java': 'text/x-java-source',
    '.js': 'text/javascript',
    '.jsx': 'text/jsx',
    '.ts': 'text/typescript',
    '.tsx': 'text/tsx',
    '.py': 'text/x-python',
    '.rb': 'text/x-ruby',
    '.php': 'application/x-httpd-php',
    '.go': 'text/x-go',
    '.rs': 'text/x-rust',
    '.swift': 'text/x-swift',
    '.kt': 'text/x-kotlin',
    '.sh': 'application/x-sh',
    '.bash': 'application/x-sh',
    '.bat': 'application/x-msdos-program',
    '.ps1': 'application/x-powershell',
    '.sql': 'application/sql',

    // Miscellaneous
    '.apk': 'application/vnd.android.package-archive',
    '.bin': 'application/octet-stream',
    '.cab': 'application/vnd.ms-cab-compressed',
    '.dll': 'application/x-msdownload',
    '.dmg': 'application/x-apple-diskimage',
    '.exe': 'application/x-msdownload',
    '.iso': 'application/x-iso9660-image',
    '.jar': 'application/java-archive',
    '.vcd': 'application/x-cdlink',
    '.xhtml': 'application/xhtml+xml',
    '.xml': 'application/xml',
    '.xul': 'application/vnd.mozilla.xul+xml'
};

const PAGE_MODE = {
    EDIT : "edit"
};

console.log("Loaded : common_constants.js");
