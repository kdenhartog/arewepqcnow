// Verifies that Apple's system TLS stack (CoreTLS via Network.framework) offers
// hybrid post-quantum key exchange by default, by capturing the ClientHello it
// emits against a raw local TCP listener and parsing supported_groups/key_share.
// Build: swiftc scripts/coretls-pq-check.swift -o /tmp/coretls-pq-check
// Run:   /tmp/coretls-pq-check   (exit 0 = PQ advertised, 1 = not, 2 = capture failed)

import Foundation
import Network
import Darwin

let X25519MLKEM768: UInt16 = 0x11EC
let groupNames: [UInt16: String] = [X25519MLKEM768: "X25519MLKEM768",
                                    0x6399: "X25519Kyber768Draft00",
                                    0x001D: "X25519", 0x0017: "P-256", 0x0018: "P-384",
                                    0x0403: "ecdsa_secp256r1_sha256", 0x0503: "ecdsa_secp384r1_sha384",
                                    0x0603: "ecdsa_secp521r1_sha521",
                                    0x0804: "rsa_pss_rsae_sha256", 0x0805: "rsa_pss_rsae_sha384",
                                    0x0806: "rsa_pss_rsae_sha512",
                                    0x0807: "ed25519", 0x0808: "ed448",
                                    0x0401: "rsa_pkcs1_sha256", 0x0501: "rsa_pkcs1_sha384",
                                    0x0601: "rsa_pkcs1_sha512",
                                    0x0904: "mldsa44", 0x0905: "mldsa65", 0x0906: "mldsa87",
                                    0x0907: "slh_dsa_sha2_128s", 0x0908: "slh_dsa_shake128s",
                                    0x0909: "slh_dsa_sha2_192s", 0x090A: "slh_dsa_shake192s",
                                    0x090B: "slh_dsa_sha2_256s", 0x090C: "slh_dsa_shake256s"]

func be16(_ d: Data, _ i: Int) -> Int { Int(d[i]) << 8 | Int(d[i + 1]) }

func parseClientHello(_ d: Data) -> (groups: [UInt16], keyShares: [UInt16], sigAlgs: [UInt16]) {
    var pos = 5                                        // TLS record header
    guard d[pos] == 0x01 else { fatalError("expected ClientHello handshake") }
    pos += 4                                           // handshake type + 3-byte length
    pos += 2 + 32                                      // legacy version + random
    pos += 1 + Int(d[pos])                             // session id (1-byte length)
    pos += 2 + be16(d, pos)                            // cipher suites
    pos += 1 + Int(d[pos])                             // compression methods
    let extEnd = pos + 2 + be16(d, pos)                // extensions block
    pos += 2

    var groups: [UInt16] = [], keyShares: [UInt16] = [], sigAlgs: [UInt16] = []
    while pos + 4 <= extEnd {
        let type = UInt16(be16(d, pos)), len = be16(d, pos + 2)
        let body = pos + 4
        if type == 0x000A {                            // supported_groups
            let end = body + len
            var g = body + 2                           // skip list length
            while g + 2 <= end {
                groups.append(UInt16(be16(d, g)))
                g += 2
            }
        } else if type == 0x0033 {                     // key_share (client entries)
            let end = body + len
            var e = body + 2                           // skip client_shares list length
            while e + 4 <= end {
                keyShares.append(UInt16(be16(d, e)))
                e += 4 + be16(d, e + 2)                // group, key length, key
            }
        } else if type == 0x000D {                     // signature_algorithms
            let end = body + len
            var s = body + 2                           // skip list length
            while s + 2 <= end {
                sigAlgs.append(UInt16(be16(d, s)))
                s += 2
            }
        }
        pos = body + len
    }
    return (groups, keyShares, sigAlgs)
}

// POSIX listener: raw TCP sink for the ClientHello (Network.framework listeners
// are blocked by sandboxed environments, plain BSD sockets are not).
var addr = sockaddr_in()
addr.sin_family = sa_family_t(AF_INET)
addr.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
addr.sin_port = 0
let fd = socket(AF_INET, SOCK_STREAM, 0)
var one: Int32 = 1
setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, socklen_t(MemoryLayout<Int32>.size))
withUnsafePointer(to: &addr) {
    $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
        precondition(bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) == 0)
    }
}
precondition(listen(fd, 1) == 0)
var bound = sockaddr_in()
var blen = socklen_t(MemoryLayout<sockaddr_in>.size)
getsockname(fd, withUnsafeMutablePointer(to: &bound) {
    $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { $0 }
}, &blen)
let port = UInt16(bound.sin_port.bigEndian)

let queue = DispatchQueue.global()
var hello: Data?
let got = DispatchSemaphore(value: 0)
let server = Thread {
    var peer = sockaddr(), peerLen = socklen_t(MemoryLayout<sockaddr>.size)
    let conn = accept(fd, &peer, &peerLen)
    var buf = Data(count: 16384)
    var read = 0
    while read < 16384 {
        let n = buf.withUnsafeMutableBytes { (p: UnsafeMutableRawBufferPointer) -> Int in
            Darwin.recv(conn, p.baseAddress!.advanced(by: read), 16384 - read, 0)
        }
        if n <= 0 { break }
        read += n
        if read >= 5 { break }                       // header first: record length is bytes 3-4
    }
    if read >= 5 {
        let recLen = 5 + (Int(buf[3]) << 8 | Int(buf[4]))
        while read < min(recLen, 16384) {
            let n = buf.withUnsafeMutableBytes { (p: UnsafeMutableRawBufferPointer) -> Int in
                Darwin.recv(conn, p.baseAddress!.advanced(by: read), recLen - read, 0)
            }
            if n <= 0 { break }
            read += n
        }
    }
    hello = buf.prefix(read)
    got.signal()
}
server.start()

let conn = NWConnection(host: NWEndpoint.Host("127.0.0.1"), port: NWEndpoint.Port(rawValue: port)!,
                        using: .tls)              // system defaults: no custom groups or protocols
conn.stateUpdateHandler = { state in
    if case .failed = state { got.signal() }      // handshake abort is fine after the hello
}
conn.start(queue: queue)

if got.wait(timeout: .now() + 10) == .timedOut || hello == nil {
    print("FAIL: no ClientHello captured within 10s"); exit(2)
}

let (groups, keyShares, sigAlgs) = parseClientHello(hello!)
let label = { (g: UInt16) in (g & 0x0F0F) == 0x0A0A ? "GREASE(0x\(String(g, radix: 16)))" : (groupNames[g] ?? String(g)) }
print("supported_groups: " + groups.map(label).joined(separator: ", "))
print("key_share entries: " + (keyShares.isEmpty ? "none" : keyShares.map(label).joined(separator: ", ")))
print("signature_algorithms: " + sigAlgs.map(label).joined(separator: ", "))
let pq = groups.contains(X25519MLKEM768) && keyShares.contains(X25519MLKEM768)
print(pq ? "PASS: system stack advertises X25519MLKEM768 by default"
         : "FAIL: X25519MLKEM768 not offered by default")
let pqSig = sigAlgs.filter { ($0 & 0xFF00) == 0x0900 }
print(pqSig.isEmpty ? "NO PQ signature schemes (ML-DSA/SLH-DSA) advertised — no PQ cert support offered"
                     : "PQ signature schemes advertised: " + pqSig.map { String($0) }.joined(separator: ", "))
exit(pq ? 0 : 1)
