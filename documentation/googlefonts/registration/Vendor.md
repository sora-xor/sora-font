# Sora vendor registration

This is an unsent draft for an authorized representative of the distributor. Soramitsu commissioned the original work from Barnbrook and released Sora as open source. The designers are Jonathan Barnbrook and Julián Moncada. Sponsorship, designer credit and vendor registration have different purposes.

Use the following draft only if Soramitsu distributes the fonts and approves the company name and proposed ID. Otherwise the actual distributor should provide its own name and ID. `SORA` is a proposal, pending Microsoft approval.

**To** [mstwsite@microsoft.com](mailto:mstwsite@microsoft.com?subject=Font%20vendor%20ID%20registration%20for%20Sora)  
**Subject** Font vendor ID registration for Sora

> Hello Microsoft Typography team,
>
> We would like to register the four-character vendor ID `SORA` for Soramitsu Co., Ltd. for distribution of the open-source Sora type family. Soramitsu commissioned the original design from Barnbrook and released it under the SIL Open Font License.
>
> The project is available at https://github.com/sora-xor/sora-font. Please let us know whether this ID is available or if you need further information.
>
> Thank you.

## After approval

Check the [Microsoft vendor register](https://learn.microsoft.com/en-us/typography/vendors/) and follow the [registration instructions](https://learn.microsoft.com/en-us/typography/vendors/register). Use the approved four characters with their exact capitalization in `VENDOR_ID` in `sources/metadata.py`. Rebuild every edition distributed under that ID. The builder writes the ID into the OS/2 table and name ID 3. The Office package uses the same value. Keep the original designer, foundry and copyright credits.

FontBakery checks a bundled copy of the register. If a newly registered ID is absent, verify the registry entry and update the checker when the new list becomes available. The review must continue to show any unresolved warning.
