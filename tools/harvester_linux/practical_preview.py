"""Small Linux preview publisher. No downloader, network, transcoding or media deletion.

The caller owns the download and supplies schema-2 snapshots after flushing bytes.
Use actual container/codec information, not a guessed extension or site name.
"""
from __future__ import annotations
import copy
import json
import threading
from progressive_integrity import protect_snapshot, externalize_integrity
from progressive_v2 import V2PreviewSession

PROFILES = {
    'separate-fmp4-h264-aac-lc', 'separate-fmp4-av1-aac-lc',
    'growing-muxed-mp4-h264-aac-lc', 'growing-muxed-mpegts-h264-aac-lc',
}


def profile_of(snapshot):
    if snapshot.get('timeline', {}).get('live') is not False:
        raise ValueError('This package accepts finite VOD only')
    tracks = [t for t in snapshot.get('tracks', []) if t.get('kind') in ('video', 'audio')]
    if len(tracks) != 2 or {t.get('kind') for t in tracks} != {'video', 'audio'}:
        raise ValueError('Expected one selected video and one selected audio track')
    video = next(t for t in tracks if t['kind'] == 'video')
    audio = next(t for t in tracks if t['kind'] == 'audio')
    if any(not t.get('required') or 'segments' in t.get('source', {}) for t in tracks):
        raise ValueError('Expected required tracks referencing growing local resources')
    if audio.get('codecHint') != 'aac-lc':
        raise ValueError('Preview unavailable: selected audio is outside this package profile')
    hint = video.get('containerHint')
    if hint != audio.get('containerHint'):
        raise ValueError('Preview unavailable: mixed containers are outside this package profile')
    separate = video.get('source', {}).get('resourceId') != audio.get('source', {}).get('resourceId')
    codec = video.get('codecHint')
    if hint == 'fmp4' and separate and codec in ('h264', 'av1'):
        return 'separate-fmp4-' + codec + '-aac-lc'
    if not separate and codec == 'h264':
        if hint in ('mp4-muxed', 'mp4-indexed'):
            return 'growing-muxed-mp4-h264-aac-lc'
        if hint == 'mpegts-growing':
            return 'growing-muxed-mpegts-h264-aac-lc'
    raise ValueError('Preview unavailable: selected source is outside the four tested profiles')


class ConfirmedPreview:
    """Serial publisher over the existing compatible SDK, with bounded wire snapshots.

    Retain this object across updates. A timeout can mean accepted: retry the SAME
    revision/draft and keep files; never manufacture a newer revision for a retry.
    Any immutable integrity indexes stay in the session directory until all reader
    leases have explicit filesClosed receipts. This class never cleans source files.
    """
    def __init__(self, client, directory, *, title='', activate=False, replace=False):
        self.client = client
        self.directory = str(directory)
        self.session = V2PreviewSession(client, self.directory, title=title,
                                        activate=activate, replace=replace)
        self.inline = None
        self.pending = None
        self.profile = None
        cap = client.request(dict(version=1, action='capabilities'))
        self.external_containers = set(cap.get('schema2Playback', {}).get('integrity', {}).get('externalIndex', {}).get('playbackContainers', []))
        self.lock = threading.RLock()

    def publish(self, draft):
        with self.lock:
            profile = profile_of(draft)
            if self.profile is not None and profile != self.profile:
                raise ValueError('Track configuration changed; create an explicit new preview')
            candidate = copy.deepcopy(draft)
            retry = self.pending is not None
            if retry:
                if candidate != self.pending[0]:
                    raise RuntimeError('Previous publication is uncertain; retry the identical draft first')
                inline, wire = self.pending[1:]
            else:
                inline = protect_snapshot(candidate, self.directory, previous=self.inline,
                                          block_bytes=4 * 1024 * 1024)
                # Never advertise RF64-only external indexes as video support.
                hints = {t.get('containerHint') for t in inline.get('tracks', [])}
                wire = (externalize_integrity(inline, self.directory)
                        if hints and hints <= self.external_containers else inline)
                if len(json.dumps(wire, ensure_ascii=False, separators=(',', ':')).encode()) > 60000:
                    raise ValueError('Preview snapshot exceeds bounded wire budget; keep ordinary download')
                self.pending = (candidate, inline, wire)
            with self.session.lock:
                reply = None
                if retry and self.session.started and not self.session.closed:
                    # update/complete need a strictly increasing revision. A lost
                    # accepted reply must be reconciled, not submitted twice.
                    actual = self.session.status()
                    expected = (wire['sessionId'], wire['generation'], wire['writer']['instanceId'], self.session.reader_id)
                    observed = (actual.get('sessionId'), actual.get('generation'), actual.get('writerInstanceId'), actual.get('readerId'))
                    if observed != expected:
                        raise RuntimeError('Uncertain publication identity; retain source files')
                    revision = int(actual.get('revision', '0'))
                    target = int(wire['revision'])
                    if revision > target:
                        raise RuntimeError('Uncertain publication was superseded; retain source files')
                    if revision == target:
                        self.session.last = copy.deepcopy(wire)
                        reply = actual
                if reply is None:
                    reply = (self.session.close(timeout=8)
                             if self.session.closed and candidate['writer']['state'] in ('failed', 'cancelled')
                             else self.session.publish(wire))
            self.inline = inline
            self.profile = profile
            self.pending = None
            return reply

    @property
    def reader_id(self):
        return self.session.reader_id

    def heartbeat(self):
        with self.lock:
            return self.session.heartbeat()

    def status(self):
        with self.lock:
            return self.session.status()

    def close(self, timeout=8):
        with self.lock:
            return self.session.close(timeout=timeout)
