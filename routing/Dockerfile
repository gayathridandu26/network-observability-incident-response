FROM quay.io/frrouting/frr:10.4.5
ARG ROUTER
RUN sed -i -e 's/^bgpd=no/bgpd=yes/' -e 's/^ospfd=no/ospfd=yes/' /etc/frr/daemons
COPY --chown=frr:frr ${ROUTER}.conf /etc/frr/frr.conf
COPY --chown=frr:frr vtysh.conf /etc/frr/vtysh.conf
