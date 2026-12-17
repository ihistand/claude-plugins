# Claude Code Plugins by Ivan Histand

Claude Code plugins for data engineering (sqlanvil-toolkit) and 3D printing workflows (stl-generator-toolkit). prd-toolkit moved to [PRDAnvil/prd-toolkit](https://github.com/PRDAnvil/prd-toolkit) on 2026-11-10. The former dataform-toolkit plugin was retired 2026-09-15; its dataform-engineering-fundamentals skill now lives in the acuantia-gcp-dataform repo. The acuantia-dataform plugin moved to Acuantia's private team marketplace (gitlab.com/acuantia/claude-plugins) on 2026-09-01 and was removed from here on 2026-09-20.

## Available Plugins

### prd-toolkit (moved)

prd-toolkit, the living PRD, moved to its own repository, [PRDAnvil/prd-toolkit](https://github.com/PRDAnvil/prd-toolkit), on 2026-11-10 (release 0.8.6). Install it from there with `/plugin marketplace add PRDAnvil/prd-toolkit` and `/plugin install prd-toolkit@prdanvil`. If you installed it from this marketplace, run `claude plugin uninstall prd-toolkit@ihistand` first.

### stl-generator-toolkit

Comprehensive toolkit for generating 3D printable STL files for woodworking jigs and fixtures with build123d. With SolidCraft installed (optional), custom jigs also come as a design you can edit and re-export.

**Features:**
- **stl-generator skill** - Pre-built scripts, build123d patterns, printer specifications (Elegoo Neptune 4 Pro), and design best practices
- **Slash commands** for common jigs:
  - `/stl-generate` - Generate custom STL files for any woodworking jig
  - `/stl-circle-jig` - Quick generation of circle cutting jigs for router work
  - `/stl-angle-wedge` - Generate angle guide wedges for compound cuts
  - `/stl-spacing-block` - Create precision spacing blocks for assembly
- **Pre-built scripts**: Circle cutting jigs, angle wedges, spacing blocks
- **Reference files**: build123d and SolidCraft patterns and printer specifications

**For full documentation:** See [stl-generator-toolkit/README.md](./stl-generator-toolkit/README.md)

## Installation

### Install from GitHub

```bash
# Add this marketplace to Claude Code
/plugin marketplace add ihistand/claude-plugins

# Or use the full GitHub URL
/plugin marketplace add https://github.com/ihistand/claude-plugins
```

### Install Plugins

```bash
# Install stl-generator-toolkit
/plugin install stl-generator-toolkit@ihistand

# Restart Claude Code for changes to take effect
```

## Usage Examples

### 3D Printing

```
User: I need a jig for cutting 300mm diameter circles for lampshade rings
Claude: /stl-circle-jig
[Generates STL file with specified dimensions, ready for 3D printing]
```

## Plugin Development

This repository follows the Claude Code plugin development best practices:

- **Marketplace structure**: Root `.claude-plugin/marketplace.json` defines available plugins
- **Plugin organization**: Each plugin in its own directory with `.claude-plugin/plugin.json`
- **Skills**: Reusable process documentation that enforces discipline
- **Commands**: Quick-access workflows for common tasks

## Repository Structure

```
claude-plugins/
├── .claude-plugin/
│   └── marketplace.json          # Marketplace definition
├── prd-toolkit/README.md         # Pointer: moved to PRDAnvil/prd-toolkit
├── stl-generator-toolkit/        # 3D printing STL generator
│   ├── .claude-plugin/
│   │   └── plugin.json           # Plugin configuration
│   ├── skills/                   # stl-generator
│   ├── commands/                 # Slash commands
│   ├── scripts/                  # Pre-built Python scripts
│   ├── references/               # build123d & SolidCraft patterns & printer specs
│   └── README.md                 # Plugin documentation
└── README.md                     # This file
```

## Author

**Ivan Histand** - Sr Data Architect

- Email: ihistand@rotoplas.com
- GitHub: [@ihistand](https://github.com/ihistand)
- LinkedIn: [ihistand](https://linkedin.com/in/ihistand)

## License

See individual plugin directories for licensing information.

## Contributing

Contributions are welcome! Please open an issue or pull request for:
- Bug fixes
- New features for existing plugins
- New plugin proposals

## Related Resources

- **GitHub Repository**: [ihistand/claude-plugins](https://github.com/ihistand/claude-plugins)
- [Claude Code Documentation](https://docs.claude.com/en/docs/claude-code)
- [Plugin Development Guide](https://docs.claude.com/en/docs/claude-code/plugins)
- [Superpowers Framework](https://github.com/obra/superpowers)
