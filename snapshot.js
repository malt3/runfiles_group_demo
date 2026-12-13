const images = [
  {
    "linux/amd64": {
      "manifest": "sha256:93170540a40928c7cccc3d31efb49a0e20b1e2a759b6b326322d3eb70e4610a9",
      "config": {
        "mediaType": "application/vnd.oci.image.config.v1+json",
        "digest": "sha256:8f7032d2283f8d924305c4346445aac12d6371d02b679f8b26fb12739bee2441",
        "size": 1183
      },
      "layers": [
        {
          "title": "Debian",
          "digest": "sha256:3b32e3bb7338c216b077e95920ae53332d81bd57f4a7393bc324432d5a3f88a2",
          "size": 49302102
        },
        {
          "title": "Java runtime",
          "size": 139597907,
          "digest": "sha256:22c812063381925964242bbb5384f54892abe10896e264824e0415644c02cb88",
          "members": [
            "rules_java#java_runtime"
          ],
          "bucket": null,
          "files": 111
        },
        {
          "title": "settings.json",
          "size": 150,
          "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
          "members": [
            "@@//resources:settings"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Gson",
          "size": 290616,
          "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
          "members": [
            "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
          ],
          "bucket": null,
          "files": 2
        },
        {
          "title": "greetings.json",
          "size": 162,
          "digest": "sha256:c39c5ae99b9373ffcf5cee5091b42ccdd5ff66bd5f3e37c02885daa1b45082e3",
          "members": [
            "@@//resources:greetings"
          ],
          "bucket": "@@//packaging:translations",
          "files": 1
        },
        {
          "title": "Greeter + libraries",
          "size": 13744,
          "digest": "sha256:41953154df3540d22647abd64008566fe78afc6abbb87ba4569bc71c0afbf993",
          "members": [
            "@@//java/com/example/greeter:greeter",
            "@@//java/com/example/model:model",
            "@@//java/com/example/service:service",
            "@@//java/com/example/util:util"
          ],
          "bucket": "@@//packaging:application_java",
          "files": 9
        }
      ]
    },
    "linux/arm64": {
      "manifest": "sha256:c2a34d0a3c5af9cfab311cb25cadd32b0de477c64875350d9c6d91bd319aca90",
      "config": {
        "mediaType": "application/vnd.oci.image.config.v1+json",
        "digest": "sha256:e86aa29edb2508023f03c5538fbe704c366d9665e31f2d10916f06f9be0ce1f4",
        "size": 1198
      },
      "layers": [
        {
          "title": "Debian",
          "digest": "sha256:6e7932d5cb5573d1bff4fb8801baad19fc72d2ae741bb046333573653944f5a5",
          "size": 49669245
        },
        {
          "title": "Java runtime",
          "size": 139331391,
          "digest": "sha256:f5a56c8b8423736f4f04038574e2cd6f32a62ad8ae2a579d40f128421c0178bf",
          "members": [
            "rules_java#java_runtime"
          ],
          "bucket": null,
          "files": 110
        },
        {
          "title": "settings.json",
          "size": 150,
          "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
          "members": [
            "@@//resources:settings"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Gson",
          "size": 290616,
          "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
          "members": [
            "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
          ],
          "bucket": null,
          "files": 2
        },
        {
          "title": "greetings.json",
          "size": 162,
          "digest": "sha256:c39c5ae99b9373ffcf5cee5091b42ccdd5ff66bd5f3e37c02885daa1b45082e3",
          "members": [
            "@@//resources:greetings"
          ],
          "bucket": "@@//packaging:translations",
          "files": 1
        },
        {
          "title": "Greeter + libraries",
          "size": 13754,
          "digest": "sha256:44cd99bf79e156f03d36b33b5e852813924ff387f2b9f1464e95133f4b43d97f",
          "members": [
            "@@//java/com/example/greeter:greeter",
            "@@//java/com/example/model:model",
            "@@//java/com/example/service:service",
            "@@//java/com/example/util:util"
          ],
          "bucket": "@@//packaging:application_java",
          "files": 9
        }
      ]
    }
  },
  {
    "linux/amd64": {
      "manifest": "sha256:8fb0b22a621df24979cd1a5fe9eaea43c23e5493b02f75bbf6b711c541124178",
      "config": {
        "mediaType": "application/vnd.oci.image.config.v1+json",
        "digest": "sha256:2d1b085d12821639e7d3b538a8b3a17935d0823fd9bfd0f9d53c117b793f87f3",
        "size": 1528
      },
      "layers": [
        {
          "title": "Debian",
          "digest": "sha256:3b32e3bb7338c216b077e95920ae53332d81bd57f4a7393bc324432d5a3f88a2",
          "size": 49302102
        },
        {
          "title": "Java runtime",
          "size": 139597907,
          "digest": "sha256:22c812063381925964242bbb5384f54892abe10896e264824e0415644c02cb88",
          "members": [
            "rules_java#java_runtime"
          ],
          "bucket": null,
          "files": 111
        },
        {
          "title": "Model",
          "size": 1511,
          "digest": "sha256:c03b2fca16322d2539ce46fd1436151fc0082660f2dfa8dacd30a2383e7b4d3f",
          "members": [
            "@@//java/com/example/model:model"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Service",
          "size": 2098,
          "digest": "sha256:befcd26dff085720472578f94370df2534409111997b6c4dc9dde4bab595735e",
          "members": [
            "@@//java/com/example/service:service"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Util",
          "size": 1165,
          "digest": "sha256:1bfa3eb340a6109563b3b8979c2cc9c3a85960c6795d18e0730a0d7f3e10e3ba",
          "members": [
            "@@//java/com/example/util:util"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "settings.json",
          "size": 150,
          "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
          "members": [
            "@@//resources:settings"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Gson",
          "size": 290616,
          "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
          "members": [
            "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
          ],
          "bucket": null,
          "files": 2
        },
        {
          "title": "Greeter",
          "size": 9665,
          "digest": "sha256:69838b0eb66d26dc46438994224a022d3d7df020444591bbf5769cf251266b15",
          "members": [
            "@@//java/com/example/greeter:greeter"
          ],
          "bucket": null,
          "files": 6
        }
      ]
    },
    "linux/arm64": {
      "manifest": "sha256:266c1864f13a4b7fd2020fa9efc33dff9cf4e5ac742f562f876cae0afeb7d935",
      "config": {
        "mediaType": "application/vnd.oci.image.config.v1+json",
        "digest": "sha256:88624a330ebe17ebf6ca7993e3c8eb9ed9e002382d46beae763fbf0100d39f5b",
        "size": 1543
      },
      "layers": [
        {
          "title": "Debian",
          "digest": "sha256:6e7932d5cb5573d1bff4fb8801baad19fc72d2ae741bb046333573653944f5a5",
          "size": 49669245
        },
        {
          "title": "Java runtime",
          "size": 139331391,
          "digest": "sha256:f5a56c8b8423736f4f04038574e2cd6f32a62ad8ae2a579d40f128421c0178bf",
          "members": [
            "rules_java#java_runtime"
          ],
          "bucket": null,
          "files": 110
        },
        {
          "title": "Model",
          "size": 1511,
          "digest": "sha256:c03b2fca16322d2539ce46fd1436151fc0082660f2dfa8dacd30a2383e7b4d3f",
          "members": [
            "@@//java/com/example/model:model"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Service",
          "size": 2098,
          "digest": "sha256:befcd26dff085720472578f94370df2534409111997b6c4dc9dde4bab595735e",
          "members": [
            "@@//java/com/example/service:service"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Util",
          "size": 1165,
          "digest": "sha256:1bfa3eb340a6109563b3b8979c2cc9c3a85960c6795d18e0730a0d7f3e10e3ba",
          "members": [
            "@@//java/com/example/util:util"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "settings.json",
          "size": 150,
          "digest": "sha256:f521fdc8d33eb98ac8227ed449ce621fc4ed96c3dd6ca0fefbf8a17f97e66b4f",
          "members": [
            "@@//resources:settings"
          ],
          "bucket": null,
          "files": 1
        },
        {
          "title": "Gson",
          "size": 290616,
          "digest": "sha256:29865a880c46355af8524e91f090df520aef620401ef6639ba214010393b26ee",
          "members": [
            "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson"
          ],
          "bucket": null,
          "files": 2
        },
        {
          "title": "Greeter",
          "size": 9676,
          "digest": "sha256:61f2c73507a8d108390dabc696a35bb777d87b5c75275a4309511df0794d5aa6",
          "members": [
            "@@//java/com/example/greeter:greeter"
          ],
          "bucket": null,
          "files": 6
        }
      ]
    }
  }
];
