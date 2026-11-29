# Interrupted local save imports

ViceHex stages imports alongside the existing encrypted save. A recovery folder named
\`.vicehex-import-*\` is created before replacement. If an import is interrupted after
the recovery journal is written, the folder is kept and further imports in that
directory and uploads from the affected library are refused.

Close ViceHex and copy the entire affected session to another location before
attempting recovery. In the recovery folder, \`pending.json\` identifies the original
target and both manifest paths, \`previous\` holds the previous encrypted image,
and \`manifest-0\` and \`manifest-1\` hold the old manifests (when present).
The original downloaded images are also kept in the session's \`orig\` directory.

For manual rollback, restore \`previous\` to the target and each saved manifest to
its corresponding path in the journal. A null manifest backup means that manifest
did not exist before the import. Keep a separate copy of the recovery folder and
remove it from the library only after checking the restored files. Alternatively,
retain the affected session as a backup and download a fresh copy from the PS5.

Recovery is conservative: a completed import interrupted before cleanup may
also leave a journal. This is not a guarantee of transaction atomicity during
power loss; the filesystem and OS determine which writes are durable. No live
PS5 restore has been verified by the automated tests.
