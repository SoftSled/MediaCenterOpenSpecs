---
title: MS-DTAG: Trust Agreement
nav: MS-DTAG: pairing
desc: Pairing. Both sides prove that they know the setup key a little at a time, and end up with each other’s certificate.
section: Extender protocols
order: 6
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dtag/9af9643b-102f-47e2-ab9e-425b17b114c9
specname: [MS-DTAG]: Device Trust Agreement Protocol
rev: revision 4.1, 1 June 2017
---
A UPnP service on the extender, called by the host with SOAP over HTTP.

| | |
|---|---|
| Service type | `urn:schemas-microsoft-com:service:mstrustagreement:1` |
| Service id | `urn:microsoft-com:serviceId:MSTA` |
| `SOAPACTION` | `"urn:schemas-microsoft-com:service:mstrustagreement:1#Exchange"`, and likewise for the others |
| Address | The `controlURL` in the extender’s [device description](/protocols/ms-rxad.html#device-description) |

## Messages

{ms} In this order. *N* is the number of rounds, 2 to 20.

| Action | The host sends | The extender answers |
|---|---|---|
| Exchange | `HostID`, `HostCertificate`, `IterationsRequired`, `HostConfirmAuthenticator` | `DeviceID`, `DeviceCertificate`, `DeviceConfirmAuthenticator` |
| Commit, *N* times | `HostID`, `Iteration`, `HostValidateAuthenticator` | `DeviceValidateAuthenticator` |
| Validate, after each Commit | `HostID`, `Iteration`, `HostValidateNonce` | `DeviceValidateNonce` |
| Confirm | `HostID`, `IterationsRequired`, `HostConfirmNonce` | `DeviceConfirmNonce` |

Each side first commits to an authenticator, and only then reveals the nonce that lets the other check it. Every round proves one piece of the password. Someone in the middle who guesses wrong has given away only the pieces so far, and the password is used once.

| Trust state | |
|---|---|
| 0 | Idle |
| 1 | Exchanging |
| 2 | Committing |
| 3 | Validating |
| 4 | Confirming |

If the next step takes longer than a minute, the state goes back to idle.

## Authenticators

{ms} A nonce is 20 random bytes. An authenticator is:

```text
Base64( HMAC-SHA1( key  = nonce,
                   text = number + password + endpoint id + certificate ) )
```

All text in UTF-8, put together without separators.

| Part | In Exchange and Confirm | In Commit and Validate |
|---|---|---|
| Number | *N*, in decimal | The round, in decimal, from 1 |
| Password | The whole one-time password | The piece for this round |
| Endpoint id | `HostID` or `DeviceID`: of the side whose authenticator it is | |
| Certificate | The Base64 text of that side’s certificate | |

> [!note] Two details the document doesn’t spell out, both checked against its own example. The endpoint id **includes** the `uuid:` prefix, and line breaks in the Base64 certificate have to be **removed**.

**Pieces of the password.** With a password of *L* characters and *N* rounds, each piece has *L* div *N* characters, and the last *L* mod *N* pieces have one more. `ThatCat` in 4 rounds is `T`, `ha`, `tC`, `at`.

### Test values

The example in the document (§4) uses password `7495`, 4 rounds and these ids. We recomputed all of these authenticators and they match.

- Host: `uuid:fe8a7384-68fe-40fd-8996-ff49e24d7e9d`
- Device: `uuid:20000000-0000-0000-0200-00125A846322`

| Authenticator | Number | Password | Nonce | Result |
|---|---|---|---|---|
| Host, round 1 | `1` | `7` | `NOq7xF1ppNMO7+mPVkyLGKfZTIo=` | `XI2NfwU5RdKuwgnkrF8MK7jAPPw=` |
| Device, round 1 | `1` | `7` | `i1p7FF8Ji3spxKOKR1Td9tTBRrk=` | `9x7dIZOLWXOqLlmrlSAOVn1NNZ8=` |
| Host, confirm | `4` | `7495` | `5GDSOp5h92XrL9CMfvdEUfcWkAE=` | `rjVF9BZrc+pGmkffVDRk4fIpjFc=` |
| Device, confirm | `4` | `7495` | `rD5m4Fgi+ifV9GS+611aO3T998Q=` | `4W3o9KV4SGjcRhdOh07W8HWxtM8=` |

The certificates are in [§4 of the document](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-dtag/9af9643b-102f-47e2-ab9e-425b17b114c9).

```python
import base64, hashlib, hmac

def authenticator(nonce, number, password, endpoint, certificate):
    text = f"{number}{password}{endpoint}{''.join(certificate.split())}"
    return base64.b64encode(hmac.new(nonce, text.encode(), hashlib.sha1).digest()).decode()

def pieces(password, rounds):
    size, longer = divmod(len(password), rounds)
    at, out = 0, []
    for i in range(rounds):
        n = size + (i >= rounds - longer)
        out.append(password[at:at + n])
        at += n
    return out
```

## The setup key

{obs} The eight digits on the TV aren’t all password. They also tell the host which of the extenders on the network the user means.

| Digits | What |
|---|---|
| 1–4 | One-time password, the one used above |
| 5–7 | Affiliation code, calculated from the root device’s UDN |
| 8 | Check digit |

```python
def setup_key(password, udn):                    # "1234", "uuid:..." exactly as in the device description
    h = 0
    for c in udn:
        h = (ord(c) + h * 8192 + (h >> 19)) & 0xFFFFFFFF
    digits = f"{password}{h % 997 + 2:03}"
    total = sum(int(d) * w for d, w in zip(digits, (3, 1, 3, 1, 3, 1, 3)))
    key = digits + str(-total % 10)
    return f"{key[:4]}-{key[4:]}"
```

SoftSled2 uses a root UDN in lower case. The check digit is the same one Wi-Fi Protected Setup uses.

## Certificates

{obs} The Base64 text isn’t just a certificate. Before the DER data there are 6 bytes:

| Offset | Size | Value |
|---|---|---|
| 0 | 4 | `00 00 01 00` |
| 4 | 2 | Length of the certificate, big-endian |
| 6 | *n* | X.509 certificate, DER |

A hardware extender’s certificate has:

| Field | Value |
|---|---|
| Key and signature | RSA 2048, SHA-1 with RSA |
| Key usage | Digital signature, non-repudiation, key encipherment, data encipherment |
| Extended key usage | Client authentication, and `1.3.6.1.4.1.311.10.5.12` (Media Center extender) |
| Subject alternative name | URI: `uuid:` and the UDN of the embedded extender device, in capitals |
| `1.3.6.1.4.1.311.20.2` | `IPSECIntermediateOffline`, as a BMPString |

`DeviceID` is that same `uuid:` address. The host checks that the certificate chains to an authority it trusts for extenders: {obs} [one of Microsoft’s own roots](/protocols/pairing-windows-11.html#the-certificate-check), unless the pairing tool has been changed.

## Errors

{ms} Returned as a UPnP error inside a SOAP fault.

| Code | Meaning |
|---|---|
| 401 | Invalid action |
| 402 | Invalid arguments |
| 403 | Out of sync: not the step we were waiting for |
| 501 | Action failed |
| 801 | Invalid endpoint |
| 802 | Invalid certificate |
| 803 | Invalid nonce: usually a wrong setup key |
