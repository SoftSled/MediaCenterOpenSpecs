---
title: MS-RXAD: Remote Experience Advertisement
nav: MS-RXAD: advertisement
desc: The host tells a paired extender where to connect and which account to use, or tells it to stay away.
section: Extender protocols
order: 7
spec: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-rxad/c0216e1a-e47e-4944-b7c7-b9011b6dab3f
specname: [MS-RXAD]: Remote Experience Advertisement Protocol
rev: revision 3.0, 1 June 2017
---
Another UPnP service on the extender, called by the host.

| | |
|---|---|
| Service type | `urn:schemas-microsoft-com:service:msremotedexperience:1` |
| Service id | `urn:schemas-microsoft-com:serviceId:MSRX` {obs} |

## AcquireNonce

{ms} Every other call needs a fresh nonce, which works once.

| Direction | Argument | |
|---|---|---|
| In | `HostId` | |
| Out | `Nonce` | A 32-bit number |
| Out | `SupportedSignatureAlgorithms` | Separated by spaces, for example `rSASSA-PSS-Default-Identifier` |
| Out | `AttachCertificate` | Whether the host should send its certificate along |

## Advertise

{ms} “You can connect now.”

| Argument | Content |
|---|---|
| `Nonce`, `HostId` | |
| `ApplicationId` | For Media Center, `uuid:f1c65f7a-c321-413d-9801-4194ebf29308` |
| `ApplicationVersion` | For example `pc3.0.0` |
| `ApplicationData` | `version=dv1.5.0,dv2.0.0;wolmac=02-00-00-00-00-01;` – extender versions it works with, and the address for waking it up |
| `HostFriendlyName` | Name to show |
| `ExperienceFriendlyName`, `ExperienceIconUri` | Name and picture of what is offered |
| `ExperienceEndpointUri` | `xsp://192.0.2.10:3390/` – where to connect with RDP |
| `ExperienceEndpointData` | `user=Mcx1-HOST;passwordlength=20;encryptedpassword=…` |
| `SignatureAlgorithm`, `Signature` | |
| `HostCertificate` | Only when asked for |

**The password** {obs}: Base64-decode it, then decrypt it with the private key of the certificate the extender used for pairing, with RSA-OAEP (SHA-1). The result is ASCII. Together with `user` it logs the extender on.

## Inhibit

{ms} “You can’t connect for now.” It has the same identification and signature arguments, with `ReasonCode` and `ReasonMessage` in place of the experience.

## Signature

{ms} The values of all arguments, in order and in UTF-8, without `Signature` and `HostCertificate`. Check it with the certificate from [pairing](/protocols/ms-dtag.html): that is what makes the message trustworthy.

## Device description

{obs} Two devices, one inside the other. The outer one is a shell, and the inner one is the extender. This one is modelled on the Linksys DMA2200’s.

```xml
<root xmlns="urn:schemas-upnp-org:device-1-0"
      xmlns:pnpx="http://schemas.microsoft.com/windows/pnpx/2005/11">
  <specVersion><major>1</major><minor>0</minor></specVersion>
  <device>
    <pnpx:X_deviceCategory>MediaDevices</pnpx:X_deviceCategory>
    <deviceType>urn:schemas-microsoft-com:device:MediaCenterExtenderMFD:1</deviceType>
    <friendlyName>Example extender</friendlyName>
    <UDN>uuid:11111111-1111-4111-8111-111111111111</UDN>
    <serviceList>
      <service>
        <serviceType>urn:schemas-microsoft-com:service:NULL:1</serviceType>
        <serviceId>urn:microsoft-com:serviceId:NULL</serviceId>
        <SCPDURL>/XD/NULL.xml</SCPDURL>
        <controlURL>/UD/?0</controlURL>
        <eventSubURL/>
      </service>
    </serviceList>
    <deviceList>
      <device xmlns:mcx="http://schemas.microsoft.com/windows/mcx/2007/06">
        <pnpx:X_compatibleId>MICROSOFT_MCX_0001</pnpx:X_compatibleId>
        <pnpx:X_deviceCategory>MediaDevices</pnpx:X_deviceCategory>
        <mcx:pakVersion>dv2.0.0</mcx:pakVersion>
        <mcx:supportedHostVersions>pc2.0.0</mcx:supportedHostVersions>
        <deviceType>urn:schemas-microsoft-com:device:MediaCenterExtender:1</deviceType>
        <friendlyName>Example extender</friendlyName>
        <UDN>uuid:22222222-2222-4222-8222-222222222222</UDN>
        <serviceList>
          <service>
            <serviceType>urn:schemas-microsoft-com:service:mstrustagreement:1</serviceType>
            <serviceId>urn:microsoft-com:serviceId:MSTA</serviceId>
            <SCPDURL>/XD/mstrustagreement.xml</SCPDURL>
            <controlURL>/UD/?1</controlURL>
            <eventSubURL/>
          </service>
          <service>
            <serviceType>urn:schemas-microsoft-com:service:msremotedexperience:1</serviceType>
            <serviceId>urn:schemas-microsoft-com:serviceId:MSRX</serviceId>
            <SCPDURL>/XD/msremotedexperience.xml</SCPDURL>
            <controlURL>/UD/?2</controlURL>
            <eventSubURL/>
          </service>
        </serviceList>
      </device>
    </deviceList>
  </device>
</root>
```

- `MICROSOFT_MCX_0001` is what makes Windows offer the device as an extender.
- The MSRX service id starts with `urn:schemas-microsoft-com`, but the MSTA id starts with `urn:microsoft-com`. That isn’t a mistake here: it’s what a real extender has.
- Both UDNs matter: the outer one goes into the [setup key](/protocols/ms-dtag.html#the-setup-key), the inner one into the certificate.
- The two UDNs have to be different, not just in upper and lower case, and a service without actions has to leave out `actionList`. Windows 11 [insists on both](/protocols/pairing-windows-11.html#changes-in-the-extender).
- Announce it with SSDP, `max-age` 1800.
