#include "integration.h"
#include <QtCore>
#include <windows.h>
#include <cstdio>
#include <stdexcept>

static void check(bool value, const char *message) { if (!value) throw std::runtime_error(message); }
static QString value(const QString &path, const QString &name = {}) {
  HKEY key = nullptr;
  if (RegOpenKeyExW(HKEY_CURRENT_USER, reinterpret_cast<LPCWSTR>(path.utf16()), 0, KEY_READ, &key)) return {};
  wchar_t text[32768]{}; DWORD size = sizeof(text), type = 0;
  auto result = RegQueryValueExW(key, name.isEmpty() ? nullptr : reinterpret_cast<LPCWSTR>(name.utf16()),
                               nullptr, &type, reinterpret_cast<BYTE *>(text), &size);
  RegCloseKey(key);
  return result == ERROR_SUCCESS && type == REG_SZ ? QString::fromWCharArray(text) : QString();
}
static void put(const QString &path, const QString &text) {
  HKEY key = nullptr;
  check(RegCreateKeyExW(HKEY_CURRENT_USER, reinterpret_cast<LPCWSTR>(path.utf16()), 0, nullptr, 0, KEY_ALL_ACCESS, nullptr, &key, nullptr) == ERROR_SUCCESS, "seed key");
  const auto code = RegSetValueExW(key, nullptr, 0, REG_SZ, reinterpret_cast<const BYTE *>(text.utf16()), DWORD((text.size()+1)*2));
  RegCloseKey(key); check(code == ERROR_SUCCESS, "seed value");
}
int main(int argc, char **argv) {
  QCoreApplication app(argc, argv);
  const auto leaf = QString("FoxicMP_C34503_%1").arg(QUuid::createUuid().toString(QUuid::Id128));
  HKEY sandbox = nullptr; bool redirected = false; int code = 1; QString error;
  QJsonObject report{{"edition", "windows-qt"}, {"privateRegistryRoot", leaf}};
  try {
    check(RegCreateKeyExW(HKEY_CURRENT_USER, reinterpret_cast<LPCWSTR>(leaf.utf16()), 0, nullptr, 0,
                         KEY_ALL_ACCESS, nullptr, &sandbox, nullptr) == ERROR_SUCCESS, "private hive");
    check(RegOverridePredefKey(HKEY_CURRENT_USER, sandbox) == ERROR_SUCCESS, "redirect HKCU"); redirected = true;
    const QString classic = "Software\\Classes\\SystemFileAssociations\\.mkv\\shell\\FoxicMP\\command";
    const QString mpc = "Software\\Classes\\MPC-BE64.mkv\\shell\\open\\command";
    const QString choice = "Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts\\.mkv\\UserChoice";
    put(classic, "classic-sentinel"); put(mpc, "mpc-sentinel"); put(choice, "user-choice-sentinel");
    QTemporaryDir dir; check(dir.isValid(), "private paths");
    const auto exe = dir.filePath(QString::fromUtf8("Плеер qt.exe"));
    QFile f(exe); check(f.open(QIODevice::WriteOnly), "test executable placeholder"); f.write("fixture"); f.close();
    const auto first = dir.filePath("profile A"), next = dir.filePath("profile B");
    const QString menu = "Software\\Classes\\SystemFileAssociations\\.mkv\\shell\\FoxicMPq\\command";
    const QString prog = "Software\\Classes\\FoxicMPq.Media\\shell\\open\\command";
    check(Integration::installForProfile(exe, first, &error), "register first");
    const auto initial = value(menu);
    check(initial.contains(QDir::toNativeSeparators(exe)) && initial.contains(QDir::toNativeSeparators(first)) && initial.endsWith(" -- \"%1\""), "quoted command and profile");
    check(value(prog) == initial, "ProgID matches menu");
    check(Integration::installForProfile(exe, first, &error) && value(menu) == initial, "idempotent install");
    check(Integration::installForProfile(exe, next, &error), "relocate profile");
    check(value(menu).contains(QDir::toNativeSeparators(next)) && !value(menu).contains(QDir::toNativeSeparators(first)), "repair stale profile");
    check(value(prog) == value(menu), "repair ProgID");
    const auto valid = value(menu);
    check(!Integration::installForProfile(dir.filePath("missing.exe"), next, &error) && value(menu) == valid, "bad path leaves registration");
    check(Integration::remove(&error) && value(menu).isEmpty(), "remove Qt menu");
    check(value(classic) == "classic-sentinel" && value(mpc) == "mpc-sentinel" && value(choice) == "user-choice-sentinel", "other apps and UserChoice unchanged");
    report["checks"] = QJsonArray{"install", "quoted-unicode-path", "profile-binding", "idempotent", "repair-path", "reject-missing-exe", "remove", "classic-preserved", "mpc-preserved", "userchoice-preserved"};
    code = 0;
  } catch (const std::exception &e) { report["error"] = QString::fromUtf8(e.what()); report["integrationError"] = error; }
  if (redirected && RegOverridePredefKey(HKEY_CURRENT_USER, nullptr) != ERROR_SUCCESS) code = 2;
  if (sandbox) RegCloseKey(sandbox);
  const auto cleanup = RegDeleteTreeW(HKEY_CURRENT_USER, reinterpret_cast<LPCWSTR>(leaf.utf16()));
  report["cleanupCode"] = int(cleanup);
  if (cleanup != ERROR_SUCCESS && cleanup != ERROR_FILE_NOT_FOUND) code = 3;
  HKEY leftover = nullptr;
  const auto absent = RegOpenKeyExW(HKEY_CURRENT_USER, reinterpret_cast<LPCWSTR>(leaf.utf16()), 0, KEY_READ, &leftover);
  if (leftover) RegCloseKey(leftover);
  report["privateRootRemoved"] = absent == ERROR_FILE_NOT_FOUND;
  if (absent != ERROR_FILE_NOT_FOUND) code = 4;
  report["result"] = code == 0 ? "PASS" : "FAIL";
  const auto bytes = QJsonDocument(report).toJson(); std::fwrite(bytes.constData(), 1, size_t(bytes.size()), stdout);
  return code;
}
