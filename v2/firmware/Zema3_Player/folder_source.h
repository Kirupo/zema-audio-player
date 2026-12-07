#pragma once
// Plays the MP3 files of one folder on the microSD card, in name order, looping.
#include <SD.h>
#include <vector>
#include "AudioTools.h"

class FolderSource : public audio_tools::AudioSource {
 public:
  // dir: folder path such as "/Music/Teddy Afro". tracks: file names (not paths) in that folder.
  void setFolder(const String &dir, const std::vector<String> &tracks) {
    if (file) file.close();
    folder = dir;
    names = tracks;
    idx = 0;
  }

  bool begin() override { idx = 0; return true; }

  Stream *nextStream(int offset) override {
    if (names.empty()) return nullptr;
    int n = names.size();
    idx = ((idx + offset) % n + n) % n;   // wrap around: the folder repeats
    return open();
  }

  Stream *selectStream(int index) override {
    if (index < 0 || index >= (int)names.size()) return nullptr;
    idx = index;
    return open();
  }

  Stream *selectStream(const char *path) override {
    if (file) file.close();
    file = SD.open(path);
    current = path;
    return file ? &file : nullptr;
  }

  int index() override { return idx; }
  int count() { return names.size(); }
  const char *toStr() override { return current.c_str(); }
  const String &title() { return names.empty() ? empty : names[idx]; }
  const String &folderPath() { return folder; }

  // playback progress 0..1 from the file position (MP3 bit rate is not needed)
  float progress() {
    if (!file || file.size() == 0) return 0;
    return (float)file.position() / (float)file.size();
  }

 private:
  Stream *open() {
    if (file) file.close();
    current = folder;
    if (!current.endsWith("/")) current += "/";
    current += names[idx];
    file = SD.open(current);
    return file ? &file : nullptr;
  }

  String folder = "/";
  String current;
  String empty;
  std::vector<String> names;
  int idx = 0;
  File file;
};
