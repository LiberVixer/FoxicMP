#pragma once
#include <QString>
#include <QVariantList>

namespace Mp4Chapters {
// Read the independent Nero chapter table without decoding media or modifying
// the file. Empty means absent/invalid; callers keep the decoder's chapters.
QVariantList read(const QString &localFile, double duration);
}
