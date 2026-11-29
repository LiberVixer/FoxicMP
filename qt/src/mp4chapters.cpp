#include "mp4chapters.h"
#include <QFile>
#include <QFileInfo>
#include <QStringDecoder>
#include <QtEndian>
#include <cmath>

namespace {
struct Box {
  qint64 payload = 0, end = 0;
};

bool findBox(QFile &file, qint64 begin, qint64 end, const char *type,
             int &budget, Box &found) {
  while (begin < end && budget-- > 0) {
    if (end - begin < 8 || !file.seek(begin)) return false;
    const auto header = file.read(8);
    if (header.size() != 8) return false;
    quint64 size = qFromBigEndian<quint32>(header.constData());
    qint64 width = 8;
    if (size == 1) {
      if (end - begin < 16) return false;
      const auto large = file.read(8);
      if (large.size() != 8) return false;
      size = qFromBigEndian<quint64>(large.constData());
      width = 16;
    } else if (!size) {
      size = quint64(end - begin);
    }
    if (size < quint64(width) || size > quint64(end - begin)) return false;
    if (header.mid(4, 4) == type) {
      found = {begin + width, begin + qint64(size)};
      return true;
    }
    begin += qint64(size);
  }
  return false;
}
}

QVariantList Mp4Chapters::read(const QString &localFile, double duration) {
  // Never open streams/devices, and never scan media payloads. The total walk
  // is bounded even for a malicious file full of tiny boxes.
  if (!std::isfinite(duration) || duration <= 0 ||
      !QFileInfo(localFile).isFile()) return {};
  QFile file(localFile);
  if (!file.open(QIODevice::ReadOnly)) return {};
  int budget = 4096;
  Box moov, udta, chpl;
  if (!findBox(file, 0, file.size(), "moov", budget, moov) ||
      !findBox(file, moov.payload, moov.end, "udta", budget, udta) ||
      !findBox(file, udta.payload, udta.end, "chpl", budget, chpl)) return {};
  // A chpl contains at most 255 titles of at most 255 UTF-8 bytes each.
  const auto length = chpl.end - chpl.payload;
  if (length < 5 || length > 68 * 1024 || !file.seek(chpl.payload)) return {};
  const auto data = file.read(length);
  if (data.size() != length) return {};
  const auto version = quint8(data[0]);
  if (version > 1) return {};
  qsizetype at = version ? 8 : 4;
  if (at >= data.size()) return {};
  const int count = quint8(data[at++]);
  QVariantList chapters;
  double previous = -1;
  for (int i = 0; i < count; ++i) {
    if (data.size() - at < 9) return {};
    const auto ticks = qFromBigEndian<quint64>(data.constData() + at);
    at += 8;
    const int size = quint8(data[at++]);
    if (size > data.size() - at) return {};
    const double time = ticks / 10000000.;
    if (time <= previous || time >= duration) return {};
    QStringDecoder utf8(QStringDecoder::Utf8);
    const QString title = utf8(QByteArrayView(data.constData() + at, size));
    if (utf8.hasError() || title.contains(QChar(0))) return {};
    at += size;
    chapters.append(QVariantMap{{"time", time}, {"title", title}});
    previous = time;
  }
  // Reject a truncated/ambiguous table as a whole, retaining the normal demux
  // path rather than mixing incompatible QuickTime and Nero chapter clocks.
  return at == data.size() ? chapters : QVariantList{};
}
